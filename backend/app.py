from flask import Flask, request, Response
from pymongo import MongoClient
from datetime import datetime, timedelta
import re
import threading
import time
import os
import unicodedata
from dotenv import load_dotenv
from twilio.twiml.messaging_response import MessagingResponse
from google_calendar import agendar_visita
from respuestas_ia import responder_con_ia

load_dotenv()

client = MongoClient(os.getenv("MONGO_URI"))
db = client["chatbot-wpp"]
visitas = db["visitas"]

app = Flask(__name__)

dias_semana = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado']
meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
         'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
horarios_disponibles = [9, 10, 11, 12, 16, 17, 18, 19]
usuarios_pendientes = {}


def normalizar_texto(texto):
    texto = texto.lower()
    return unicodedata.normalize('NFD', texto).encode('ascii', 'ignore').decode("utf-8")


def traducir_fecha(fecha):
    dia_semana = dias_semana[fecha.weekday()]
    mes = meses[fecha.month - 1]
    return f"{dia_semana} {fecha.day} de {mes}"


def fechas_disponibles():
    hoy = datetime.now()
    fechas = []
    for i in range(15):
        dia = hoy + timedelta(days=i)
        if dia.weekday() < 6:
            for hora in horarios_disponibles:
                if not visitas.find_one({"fecha": datetime(dia.year, dia.month, dia.day, hora)}):
                    fechas.append(dia)
                    break
    return fechas


def formatear_fechas(fechas):
    return "\n".join([f"• {traducir_fecha(f)}" for f in fechas])


def quiere_reservar(texto):
    texto = normalizar_texto(texto)
    claves = [
        "quiero reservar", "quiero agendar", "quiero coordinar una visita",
        "me gustaría agendar", "puedo agendar", "puedo reservar", "puedo coordinar",
        "quisiera reservar", "quisiera agendar", "quisiera coordinar",
        "quiero programar", "puedo programar", "quisiera programar",
        "quiero ir a ver", "puedo ir a ver", "puedo ir", "quiero ver",
        "puedo pasar a ver", "me paso a ver", "paso a verlo", "puedo pasar",
        "puedo darme una vuelta", "puedo dar una vuelta", "paso a dar una vuelta",
        "quiero hacer una visita", "quiero visitar", "quiero ver el ph",
        "quiero ver el depto", "quiero ver el departamento",
        "quiero una visita", "puedo hacer una visita", "puedo ver el ph",
        "puedo ir al ph", "puedo ir al depto", "puedo ir al departamento",
        "me quiero acercar", "me puedo acercar", "puedo pasar por el ph",
        "che, puedo ir?", "che puedo pasar?", "lo puedo ir a ver?",
        "lo quiero ir a ver", "puedo pasarlo a ver", "me puedo dar una vuelta?",
        "puedo ir a conocerlo?", "lo puedo ver en persona?", "voy a ver el ph?",
        "quiero haser una visita", "kiero ir a ver", "kiero hacer una visita",
        "kiero visitar", "kiero agendar", "puedo ir a berlo", "puedo ir aver",
        "quiero hacer una visita al ph", "quiero ver el ph en alquiler",
        "quiero ver el depto en alquiler", "puedo visitar el ph",
        "quiero conocer el ph", "puedo conocer el departamento"
    ]
    return any(clave in texto for clave in claves)


def parsear_fecha(texto):
    texto = normalizar_texto(texto)
    match = re.search(r"(lunes|martes|miercoles|jueves|viernes|sabado)\s+(\d{1,2})\s+de\s+(\w+)\s+a\s+las\s+(\d{1,2})", texto)
    if not match:
        return None
    dia_texto, numero_dia, mes_texto, hora = match.groups()
    try:
        numero_dia = int(numero_dia)
        hora = int(hora)
        mes = meses.index(mes_texto) + 1
    except ValueError:
        return "fuera_de_rango"

    hoy = datetime.now()
    for i in range(15):
        posible_fecha = hoy + timedelta(days=i)
        if (posible_fecha.day == numero_dia and
                posible_fecha.month == mes and
                posible_fecha.weekday() < 6):
            return datetime(posible_fecha.year, mes, numero_dia, hora)
    return "fuera_de_rango"


def marcar_visitadas():
    while True:
        ahora = datetime.now()
        visitas.update_many({"fecha": {"$lt": ahora}, "estado": "pendiente"},
                            {"$set": {"estado": "visitó"}})
        time.sleep(600)


@app.route("/mensaje", methods=["POST"])
def mensaje():
    data = request.values
    texto = data.get("Body", "").strip()
    telefono = data.get("From", "").split(":")[-1]
    resp = MessagingResponse()

    estado = usuarios_pendientes.get(telefono)

    # Limpiar estado si ya hay una visita pendiente en base
    if estado and visitas.find_one({"telefono": telefono, "estado": "pendiente"}):
        usuarios_pendientes.pop(telefono, None)

    # Cancelar visita
    if normalizar_texto(texto) in ["cancelar", "cancelar visita", "anular", "anular reserva"]:
        visitas.update_many(
            {"telefono": telefono, "estado": "pendiente"},
            {"$set": {"estado": "cancelada"}}
        )
        usuarios_pendientes.pop(telefono, None)
        resp.message("Tu visita pendiente fue cancelada. Podés reservar una nueva cuando quieras.")
        return str(resp)

    # Confirmar nombre
    if isinstance(estado, dict) and "fecha" in estado:
        nombre_completo = texto.strip()
        fecha = estado["fecha"]
        visitas.insert_one({
            "nombre": nombre_completo,
            "telefono": telefono,
            "fecha": fecha,
            "estado": "pendiente"
        })

        try:
            agendar_visita(nombre_completo, telefono, fecha)
        except Exception as e:
            print(f"[ERROR] No se pudo agendar en Google Calendar: {e}")

        usuarios_pendientes.pop(telefono)
        resp.message(f"Gracias {nombre_completo}, tu visita fue confirmada para el {traducir_fecha(fecha)} a las {fecha.hour} hs. ¡Nos vemos!")
        return str(resp)

    # Quiere reservar
    if quiere_reservar(texto):
        if visitas.find_one({"telefono": telefono, "estado": "pendiente"}):
            resp.message("Ya tenés una visita pendiente registrada. Si querés reprogramarla, escribí 'cancelar' o pedí otro horario.")
            return str(resp)
        dias = formatear_fechas(fechas_disponibles())
        resp.message(f"¡Hola! Para reservar una visita, escribí algo como:\n'miércoles 30 de julio a las 10'\n\n*Días disponibles:*\n{dias}")
        return str(resp)

    # Escribió una fecha
    posible_fecha = parsear_fecha(texto)
    if posible_fecha == "fuera_de_rango":
        dias = formatear_fechas(fechas_disponibles())
        resp.message(f"La agenda está disponible para los próximos 15 días (excepto domingos). Días disponibles:\n{dias}")
        return str(resp)

    if posible_fecha:
        if posible_fecha.hour not in horarios_disponibles:
            resp.message("Ese horario no está disponible. Podés elegir entre 9 a 12 o 16 a 19 hs.")
            return str(resp)

        if visitas.find_one({"fecha": posible_fecha}):
            hora_anterior = posible_fecha.hour - 1
            hora_siguiente = posible_fecha.hour + 1
            opciones = []
            if hora_anterior in horarios_disponibles and not visitas.find_one({"fecha": posible_fecha.replace(hour=hora_anterior)}):
                opciones.append(f"{hora_anterior} hs")
            if hora_siguiente in horarios_disponibles and not visitas.find_one({"fecha": posible_fecha.replace(hour=hora_siguiente)}):
                opciones.append(f"{hora_siguiente} hs")
            sugerencia = " o ".join(opciones) if opciones else "otro día u horario"
            resp.message(f"Ese horario ya está reservado. ¿Querés probar con {sugerencia}?")
            return str(resp)

        usuarios_pendientes[telefono] = {"fecha": posible_fecha}
        resp.message("Para confirmar tu visita, por favor escribime tu *nombre completo*.")
        return str(resp)

    # IA si no hay reserva pendiente
    if telefono not in usuarios_pendientes or isinstance(usuarios_pendientes[telefono], dict):
        respuesta_ia = responder_con_ia(texto)
        if respuesta_ia:
            resp.message(respuesta_ia)
            return str(resp)

    # Saludos simples
    if normalizar_texto(texto) in ["hola", "buenas", "buen dia", "buenas tardes", "buenas noches", "holaaa", "hola!"]:
        resp.message("¡Hola! ¿Querés coordinar una visita al departamento? Podés escribirme:\n\n*'miércoles 30 de julio a las 10'* o algo como *'quiero reservar una visita'*.")
        return str(resp)

    # Por defecto
    resp.message("Por favor escribí la fecha como 'miércoles 30 de julio a las 10' o saludame con 'hola'.")
    return str(resp)

@app.route("/", methods=["GET"])
def index():
    return "Chatbot WhatsApp corriendo correctamente."


if __name__ == "__main__":
    threading.Thread(target=marcar_visitadas, daemon=True).start()
    app.run(debug=True)
