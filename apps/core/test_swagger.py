"""Pruebas de OpenAPI / Swagger y de las seis operaciones REST documentadas."""

from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import Rol, Usuario
from apps.questions.models import Categoria, OpcionRespuesta, Pregunta
from apps.quizzes.models import Cuestionario, CuestionarioPregunta, EstadoCuestionario


class SwaggerYOperacionesRestTest(APITestCase):
    def setUp(self):
        self.rol_admin = Rol.objects.get(nombre="Administrador")
        self.rol_estudiante = Rol.objects.get(nombre="Estudiante")
        self.admin = Usuario.objects.create_user(
            codigo="ADM-SWAG-01",
            nombre="Admin Swagger",
            correo="admin.swagger@itp.edu.co",
            rol=self.rol_admin,
            password="PasswordSegura123!",
        )
        self.estudiante = Usuario.objects.create_user(
            codigo="EST-SWAG-01",
            nombre="Estudiante Swagger",
            correo="est.swagger@itp.edu.co",
            rol=self.rol_estudiante,
            password="PasswordSegura123!",
        )
        self.categoria = Categoria.objects.create(
            nombre="Lectura crítica Swagger",
            descripcion="Eje de prueba",
        )
        self.pregunta = Pregunta.objects.create(
            categoria=self.categoria,
            creado_por=self.admin,
            enunciado="Pregunta inicial para prueba REST.",
            puntaje="1.00",
        )
        OpcionRespuesta.objects.create(
            pregunta=self.pregunta, texto_opcion="Correcta", es_correcta=True
        )
        OpcionRespuesta.objects.create(
            pregunta=self.pregunta, texto_opcion="Incorrecta", es_correcta=False
        )
        ahora = timezone.now()
        self.cuestionario = Cuestionario.objects.create(
            nombre="Simulacro Swagger TyT",
            docente=self.admin,
            fecha_apertura=ahora - timedelta(hours=1),
            fecha_cierre=ahora + timedelta(hours=2),
            tiempo_limite_minutos=30,
            intentos_permitidos=2,
            calificacion_maxima="5.00",
            calificacion_aprobacion="3.00",
            estado=EstadoCuestionario.DISPONIBLE,
        )
        CuestionarioPregunta.objects.create(
            cuestionario=self.cuestionario,
            pregunta=self.pregunta,
            orden=1,
            puntaje="1.00",
        )

    def _autenticar(self, correo, password="PasswordSegura123!"):
        respuesta = self.client.post(
            "/api/auth/login/",
            {"correo": correo, "password": password},
            format="json",
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {respuesta.data['access']}"
        )

    def test_schema_y_swagger_ui_disponibles(self):
        schema_resp = self.client.get("/api/schema/", HTTP_ACCEPT="application/json")
        self.assertEqual(schema_resp.status_code, status.HTTP_200_OK)
        schema = schema_resp.json()
        self.assertEqual(schema["openapi"][:2], "3.")
        self.assertIn("jwtAuth", schema["components"]["securitySchemes"])
        for ruta in (
            "/api/auth/login/",
            "/api/simulacros/",
            "/api/preguntas/",
            "/api/intentos/",
            "/api/resultados/",
            "/api/reportes/",
            "/api/preguntas/{id}/",
        ):
            self.assertIn(ruta, schema["paths"])

        docs_resp = self.client.get("/api/docs/")
        self.assertEqual(docs_resp.status_code, status.HTTP_200_OK)
        self.assertContains(docs_resp, "/api/schema/")

    def test_acceso_no_autorizado_y_prohibido(self):
        # Sin token -> 401
        self.assertEqual(
            self.client.get("/api/preguntas/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get("/api/reportes/").status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        # Estudiante sin permiso en PATCH /api/preguntas/{id}/ -> 403
        self._autenticar(self.estudiante.correo)
        self.assertEqual(
            self.client.patch(
                f"/api/preguntas/{self.pregunta.id}/",
                {"enunciado": "Intento no autorizado"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_seis_operaciones_rest_con_datos_reales(self):
        # 1. GET /api/simulacros/ (estudiante)
        self._autenticar(self.estudiante.correo)
        simulacros = self.client.get("/api/simulacros/")
        self.assertEqual(simulacros.status_code, status.HTTP_200_OK)
        self.assertTrue(
            any(item["id"] == self.cuestionario.id for item in simulacros.data)
        )

        # 2. POST /api/intentos/ (estudiante)
        intento = self.client.post(
            "/api/intentos/",
            {"cuestionario_id": self.cuestionario.id},
            format="json",
        )
        self.assertEqual(intento.status_code, status.HTTP_201_CREATED)
        self.assertEqual(intento.data["cuestionario"], self.cuestionario.id)

        # 3. GET /api/resultados/ (estudiante)
        resultados = self.client.get("/api/resultados/")
        self.assertEqual(resultados.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(resultados.data), 1)

        # 4. GET /api/preguntas/ (admin)
        self._autenticar(self.admin.correo)
        preguntas = self.client.get(f"/api/preguntas/?categoria={self.categoria.id}")
        self.assertEqual(preguntas.status_code, status.HTTP_200_OK)
        self.assertEqual(preguntas.data["count"], 1)

        # 5. PATCH /api/preguntas/{id}/ (admin) sobre una pregunta sin intentos asociados
        pregunta_editable = Pregunta.objects.create(
            categoria=self.categoria,
            creado_por=self.admin,
            enunciado="Pregunta editable para PATCH REST.",
            puntaje="1.00",
        )
        OpcionRespuesta.objects.create(
            pregunta=pregunta_editable, texto_opcion="A", es_correcta=True
        )
        OpcionRespuesta.objects.create(
            pregunta=pregunta_editable, texto_opcion="B", es_correcta=False
        )
        editada = self.client.patch(
            f"/api/preguntas/{pregunta_editable.id}/",
            {"enunciado": "Pregunta actualizada vía PATCH REST."},
            format="json",
        )
        self.assertEqual(editada.status_code, status.HTTP_200_OK)
        self.assertEqual(
            editada.data["enunciado"], "Pregunta actualizada vía PATCH REST."
        )

        # 6. GET /api/reportes/ con filtros año, curso y eje (admin)
        anio = timezone.now().year
        reportes = self.client.get(
            f"/api/reportes/?anio={anio}&curso={self.cuestionario.id}&eje={self.categoria.id}"
        )
        self.assertEqual(reportes.status_code, status.HTTP_200_OK)
        self.assertIn("indicadores", reportes.data)
        self.assertIn("resultados", reportes.data)
