"""Extensión OpenAPI para documentar AutenticacionJWTActiva como Bearer JWT."""

from drf_spectacular.extensions import OpenApiAuthenticationExtension


class AutenticacionJWTActivaScheme(OpenApiAuthenticationExtension):
    target_class = "apps.accounts.authentication.AutenticacionJWTActiva"
    name = "jwtAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": (
                "Token JWT obtenido en POST /api/auth/login/. "
                "Ingresa únicamente el valor del campo access."
            ),
        }
