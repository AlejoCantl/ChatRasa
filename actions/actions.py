from typing import Any, Text, Dict, List
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher
from rasa_sdk.events import SlotSet, AllSlotsReset
import requests

class ActionProcessLogin(Action):
    def name(self) -> Text:
        return "action_process_login"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        
        username = next(tracker.get_latest_entity_values("username"), None)
        password = next(tracker.get_latest_entity_values("password"), None)
        
        print(f"🔐 DEBUG Login - Username: {username}, Password: {password}")
        
        if not username or not password:
            dispatcher.utter_message(response="utter_login_failed")
            return [SlotSet("rol", None)]

        try:
            response = requests.post(
                "http://localhost:3000/usuario/login",
                json={"username": username, "password": password}
            )
            response.raise_for_status()
            data = response.json()

            if data.get("message") == "Inicio de sesión exitoso":
                user_data = data.get("data", {})
                rol = user_data.get('rol')
                
                dispatcher.utter_message(
                    text=f"¡Bienvenido(a), {rol} {user_data.get('nombre')} {user_data.get('apellido')}!"
                )
                
                # Limpiar todo y preparar para diagnóstico
                return [
                    SlotSet("username", username),
                    SlotSet("rol", rol),
                    SlotSet("nombre", user_data.get("nombre")),
                    SlotSet("apellido", user_data.get("apellido")),
                    SlotSet("identificacion", user_data.get("identificacion")),
                    SlotSet("answers", []),  # Lista vacía para respuestas
                    SlotSet("current_question", "1"),  # Empezar con pregunta 1
                ]
            else:
                dispatcher.utter_message(response="utter_login_failed")
                return [SlotSet("rol", None)]
                
        except requests.RequestException as e:
            print(f"❌ Error en login: {e}")
            dispatcher.utter_message(response="utter_login_failed")
            return [SlotSet("rol", None)]

class ActionStartDiagnosis(Action):
    """Inicia el proceso de diagnóstico preguntando la primera pregunta"""
    
    def name(self) -> Text:
        return "action_start_diagnosis"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        dispatcher.utter_message(response="utter_welcome_and_start")
        dispatcher.utter_message(response="utter_ask_question_1")
        return []

from rasa_sdk.events import SlotSet, AllSlotsReset, FollowupAction

class ActionProcessAnswer(Action):
    """Procesa cada respuesta y avanza a la siguiente pregunta"""
    
    def name(self) -> Text:
        return "action_process_answer"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        current_question = tracker.get_slot("current_question")
        answers = tracker.get_slot("answers") or []
        intent = tracker.latest_message.get("intent", {}).get("name")
        
        print(f"🔍 Procesando pregunta {current_question}, intent: {intent}")
        print(f"📊 Respuestas anteriores: {answers}")
        
        # Determinar si la respuesta es True o False
        if intent == "responder_si":
            answer_value = True
            print(f"✅ Respuesta SI - Valor: {answer_value}")
        elif intent == "responder_no":
            answer_value = False
            print(f"✅ Respuesta NO - Valor: {answer_value}")
        else:
            print(f"❌ Respuesta inválida: {intent}")
            dispatcher.utter_message(response="utter_invalid_response")
            self._ask_current_question(dispatcher, current_question)
            return []
        
        # Guardar la respuesta
        answers.append(answer_value)
        print(f"💾 Respuestas actualizadas: {answers}")
        
        # Avanzar a la siguiente pregunta o finalizar
        if current_question == "1":
            print("➡️ Avanzando a pregunta 2")
            dispatcher.utter_message(response="utter_ask_question_2")
            return [SlotSet("answers", answers), SlotSet("current_question", "2")]
        
        elif current_question == "2":
            print("➡️ Avanzando a pregunta 3")
            dispatcher.utter_message(response="utter_ask_question_3")
            return [SlotSet("answers", answers), SlotSet("current_question", "3")]
        
        elif current_question == "3":
            print("➡️ Avanzando a pregunta 4")
            dispatcher.utter_message(response="utter_ask_question_4")
            return [SlotSet("answers", answers), SlotSet("current_question", "4")]
        
        elif current_question == "4":
            print("➡️ Avanzando a pregunta 5")
            dispatcher.utter_message(response="utter_ask_question_5")
            return [SlotSet("answers", answers), SlotSet("current_question", "5")]
        
        elif current_question == "5":
            # Última pregunta completada
            print(f"🎯 Todas las respuestas completadas: {answers}")
            
            # SOLO ESTA LÍNEA NUEVA - Forzar la ejecución del submit
            return [
                SlotSet("answers", answers), 
                SlotSet("current_question", "completed"),
                FollowupAction("action_submit_diagnosis")  # ← ÚNICO CAMBIO
            ]
    
    def _ask_current_question(self, dispatcher: CollectingDispatcher, current_question: str):
        """Vuelve a preguntar la pregunta actual"""
        if current_question == "1":
            dispatcher.utter_message(response="utter_ask_question_1")
        elif current_question == "2":
            dispatcher.utter_message(response="utter_ask_question_2")
        elif current_question == "3":
            dispatcher.utter_message(response="utter_ask_question_3")
        elif current_question == "4":
            dispatcher.utter_message(response="utter_ask_question_4")
        elif current_question == "5":
            dispatcher.utter_message(response="utter_ask_question_5")

class ActionSubmitDiagnosis(Action):
    def name(self) -> Text:
        return "action_submit_diagnosis"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        identificacion = tracker.get_slot("identificacion")
        answers = tracker.get_slot("answers") or []
        
        print(f"📊 Enviando diagnóstico con {len(answers)} respuestas: {answers}")

        if len(answers) != 5:
            print(f"❌ Error: Se esperaban 5 respuestas, pero hay {len(answers)}")
            dispatcher.utter_message(text="Error: No se completaron todas las preguntas.")
            return []

        # Construir el payload
        payload = {
            "identificacion": identificacion,
            "respuestas": [
                {"id_pregunta": i + 1, "respuesta_valor": bool(answers[i])}
                for i in range(len(answers))
            ]
        }

        print(f"📦 Enviando payload: {payload}")

        try:
            response = requests.post("http://localhost:3000/respuesta/add", json=payload)
            response.raise_for_status()
            data = response.json()
            diagnostico = data.get("diagnostico", {})
            
            print(f"✅ Diagnóstico recibido: {diagnostico}")

            return [
                SlotSet("diagnostico_nombre", diagnostico.get("nombre")),
                SlotSet("diagnostico_descripcion", diagnostico.get("descripcion")),
                SlotSet("diagnostico_recomendaciones", diagnostico.get("recomendaciones")),
                SlotSet("diagnostico_nivel_gravedad", diagnostico.get("nivel_gravedad")),
                SlotSet("current_question", None),
                FollowupAction("utter_diagnosis_result")
            ]
            
        except requests.RequestException as e:
            print(f"❌ Error al enviar diagnóstico: {e}")
            dispatcher.utter_message(text="Hubo un error al enviar el diagnóstico al servidor.")
            return []

class ActionEndSession(Action):
    def name(self) -> Text:
        return "action_end_session"

    def run(self, dispatcher: CollectingDispatcher, tracker: Tracker, domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:
        dispatcher.utter_message(response="utter_despedirse")
        return [AllSlotsReset()]