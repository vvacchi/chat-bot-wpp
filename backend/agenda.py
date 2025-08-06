from db import visitas
from datetime import datetime

def horario_disponible(fecha, hora):
    count = visitas.count_documents({
        "fecha": fecha,
        "hora": hora,
        "estado": { "$in": ["pendiente", "confirmado"] }
    })
    return count == 0

def guardar_reserva(telefono, nombre, fecha, hora):
    visita = {
        "telefono": telefono,
        "nombre": nombre,
        "fecha": fecha,   # en formato string YYYY-MM-DD
        "hora": hora,     # en int: 9, 10, 11, etc.
        "estado": "pendiente",
        "timestamp": datetime.utcnow()
    }
    visitas.insert_one(visita)
