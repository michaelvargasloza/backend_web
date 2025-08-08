import os
import google.generativeai as genai
from django.http import JsonResponse
from datetime import datetime, timedelta

genai.configure(api_key="YOUR_API_KEY")

def saludar(request):
    nombre = request.GET.get('nombre', 'Desconocido')
    return JsonResponse({"mensaje": f"Hola {nombre}"})

def status_device(request):
    try:
        name = request.GET.get('name', 'Desconocido')
        date_str = request.GET.get('date_str')
        latitude = request.GET.get('latitude')
        longitude = request.GET.get('longitude')
        satellites = int(request.GET.get('satellites', 0))
        speed = float(request.GET.get('speed', 0))

        if not latitude or not longitude or not date_str:
            return JsonResponse({"error": "Parámetros fecha, latitud y longitud son requeridos"}, status=400)

        try:
            date = datetime.fromisoformat(date_str)
        except ValueError:
            return JsonResponse({"error": "Formato de fecha inválido. Usa ISO, p. ej. 2025-08-08T12:00:00"}, status=400)

        # Fechas de referencia
        date_today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        date_param = datetime.now() - timedelta(hours=3)
        date_limit = datetime.now() - timedelta(days=7)

        time_difference = get_time_difference(date)

        # Lógica de estado
        if date > date_today:
            if date > date_param:
                status_device_text = "Se encuentra reportando normalmente."
                status_actions = "No se requiere ninguna acción."
                status_satellites = "Se encuentra con cobertura GPS." if satellites >= 1 else "Se encuentra con pequeñas fallas de cobertura GPS."
                status_speed = "Actualmente se encuentra en movimiento." if speed > 0 else "Actualmente se encuentra detenido."
            else:
                status_device_text = f"Ha dejado de reportar hace un par de horas ({time_difference}), igualmente reportó el día de hoy."
                status_actions = (
                    "Verifique que el vehículo esté encendido y de preferencia en movimiento, "
                    "puede solicitar mantenimiento remoto, si no responde en unos minutos puede solicitar mantenimiento físico al dispositivo GPS."
                )
                status_satellites = "Con cobertura GPS." if satellites >= 1 else "Puede que actualmente tenga fallas de cobertura GPS."
                status_speed = "Su último reporte indica que estaba en movimiento." if speed > 0 else "Su último reporte indica que estaba detenido."
        else:
            if date > date_limit:
                status_device_text = f"No se encuentra reportando normalmente ({time_difference})."
                status_actions = (
                    "Verifique que el vehículo esté encendido y de preferencia en movimiento, "
                    "puede solicitar mantenimiento remoto, si no responde en unos minutos puede solicitar mantenimiento físico al dispositivo GPS."
                )
                status_satellites = "Se encontraba con cobertura GPS." if satellites >= 1 else "Presenta fallas de cobertura GPS."
                status_speed = "Dejó de reportar en movimiento." if speed > 0 else "Dejó de reportar detenido."
            else:
                status_device_text = f"No se encuentra reportando desde hace más de 7 días ({time_difference})."
                status_actions = (
                    "Puede solicitar mantenimiento remoto, si no responde en unos minutos solicite directamente el mantenimiento físico al dispositivo GPS."
                )
                status_satellites = "Se encontraba con cobertura GPS." if satellites >= 1 else "Presenta fallas de cobertura GPS."
                status_speed = "Dejó de reportar en movimiento." if speed > 0 else "Dejó de reportar detenido."

        total_response = (
            f"El vehículo {name} {status_device_text} {status_speed} "
            f"{status_satellites} {status_actions}"
        )

        # Consulta a Gemini para embellecer la respuesta
        prompt = (
            f"{total_response}\n"
            "Redacta esto de forma amable, breve y clara para un usuario, debes mantener en la respuesta la información que se te ha proporcionado, considera que eres parte del departamento técnico de la empresa Total Radio Systems Ltda., la única referencia con la que cuentas es el correo de atención al cliente (atc@trs.com.bo) y el número celular de atención  al cliente (+591) 72004128 en caso de ser necesario."
        )

        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        ai_text = response.text

        maps_link = f"https://www.google.com/maps?q={latitude},{longitude}"

        return JsonResponse({
            "name": name,
            "date": date_str,
            "location": maps_link,
            "status": total_response,
            "status_ai": ai_text
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

def get_time_difference(d_date_satellite):
    try:
        current_date = datetime.now()
        difference = current_date - d_date_satellite
        seconds = int(difference.total_seconds())
        minutes = seconds // 60
        hours = minutes // 60
        days = hours // 24
        remaining_hours = hours % 24
        remaining_minutes = minutes % 60
        remaining_seconds = seconds % 60
        if days > 0:
            return f"{days} d {remaining_hours} hrs"
        elif hours > 0:
            return f"{hours} h {remaining_minutes} min"
        elif minutes > 0:
            return f"{minutes} m {remaining_seconds} seg"
        else:
            return f"{seconds} s"
    except Exception as e:
        print(e)
        return None