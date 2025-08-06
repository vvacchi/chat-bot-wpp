# Bot de WhatsApp para Gestión de Visitas con IA y Agenda Automatizada

Este proyecto consiste en un bot desarrollado en Python que interactúa con usuarios a través de WhatsApp utilizando la API de Twilio. Su funcionalidad principal es la gestión automática de turnos para visitas a un departamento en alquiler, incluyendo validaciones de horario, sugerencias inteligentes y respuestas asistidas por inteligencia artificial.

## Funcionalidades implementadas

- **Agenda de visitas**:
  - Reserva automática de turnos dentro de los días y horarios disponibles (lunes a sábado, de 9 a 13 y de 16 a 19).
  - Rechazo de reservas fuera del rango permitido.
  - Evita superposición de turnos confirmados.
  - Actualiza automáticamente el estado de visitas pasadas a “visitó”.
  - Elimina los domingos como opción.
  - Mensajes de confirmación y respuestas totalmente en español.

- **Reconocimiento de fecha y horario**:
  - El bot interpreta fechas como “miércoles 30 de agosto a las 10”.
  - Si el horario solicitado está ocupado, sugiere dos turnos cercanos disponibles.
  - Soporta días escritos con o sin tilde, y sin importar mayúsculas/minúsculas.
  - Muestra días y horarios disponibles en formato natural en español.

- **Captura de datos del usuario**:
  - Obtiene automáticamente el número de teléfono de quien escribe.
  - Solicita el nombre completo si aún no fue registrado.

- **Base de datos**:
  - Conexión con MongoDB para guardar y consultar reservas.
  - La colección usada es `visitas`, dentro de la base de datos `chatbot-wpp`.

- **Respuesta inteligente con IA**:
  - El bot puede contestar preguntas relacionadas con el departamento utilizando un modelo de lenguaje que accede a información predefinida.

## Archivos privados (no incluidos en el repositorio)

- `google_calendar.py`: archivo con credenciales de la API de Google Calendar y lógica de sincronización de turnos con la agenda.
- `respuestas_ia.py`: contiene el prompt principal y la lógica de generación de respuestas con inteligencia artificial.
- `.env`: variables de entorno con credenciales de Twilio y configuración de MongoDB.

Estos archivos están excluidos por razones de seguridad y privacidad.

## Requisitos

- Python 3.10+
- Twilio
- Flask
- PyMongo
- python-dotenv
- openai (opcional, para respuestas inteligentes)

Podés instalar las dependencias con:

```bash
pip install -r backend/requirements.txt
