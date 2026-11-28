"""API de administración del banco de preguntas."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import (
    HasModulePermission,
    PuedeConsultarCategorias,
    filtrar_por_alcance,
    permiso_de_vista,
    tiene_permiso,
)

from .models import Categoria, EstadoContenido, Pregunta
from .pagination import PaginacionPreguntas
from .serializers import CategoriaSerializer, PreguntaSerializer


class ListaCategoriasView(generics.ListCreateAPIView):
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated, PuedeConsultarCategorias]
    required_permissions = {
        "list": [("categorias", "ver"), ("preguntas", "ver")],
        "create": ("categorias", "crear"),
    }
    permiso_requerido = "CATEGORIAS.GESTIONAR"

    def get_queryset(self):
        permiso = permiso_de_vista(self.request, self)
        if self.request.method in {"GET", "HEAD"} and not tiene_permiso(
            self.request, "CATEGORIAS", "VER"
        ):
            permiso = "PREGUNTAS.VER"
        return filtrar_por_alcance(
            Categoria.objects.all(),
            self.request.user,
            permiso,
            None,
            request=self.request,
        )


class DetalleCategoriaView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = CategoriaSerializer
    permission_classes = [IsAuthenticated, HasModulePermission]
    required_permissions = {
        "retrieve": ("categorias", "ver"),
        "update": ("categorias", "editar"),
        "destroy": ("categorias", "desactivar"),
    }

    def get_queryset(self):
        return filtrar_por_alcance(
            Categoria.objects.all(),
            self.request.user,
            permiso_de_vista(self.request, self),
            None,
            request=self.request,
        )

    def perform_destroy(self, instance):
        instance.estado = EstadoContenido.INACTIVO
        instance.save(update_fields=["estado"])


@extend_schema_view(
    get=extend_schema(
        tags=["Banco de preguntas"],
        summary="Consultar preguntas autorizadas",
        description=(
            "Lista las preguntas del banco respetando el rol y alcance del usuario (`PREGUNTAS.VER`). "
            "Permite filtrar por búsqueda de texto, categoría/eje temático, tipo y estado."
        ),
        parameters=[
            OpenApiParameter("search", OpenApiTypes.STR, description="Texto a buscar en enunciado o texto base."),
            OpenApiParameter("categoria", OpenApiTypes.INT, description="ID numérico de la categoría o eje temático."),
            OpenApiParameter(
                "tipo",
                OpenApiTypes.STR,
                enum=["MULTIPLE", "VERDADERO_FALSO"],
                description="Tipo de pregunta.",
            ),
            OpenApiParameter(
                "estado",
                OpenApiTypes.STR,
                enum=["Activo", "Inactivo"],
                description="Estado de la pregunta.",
            ),
            OpenApiParameter("page", OpenApiTypes.INT, description="Número de página."),
        ],
        responses={
            200: PreguntaSerializer(many=True),
            400: OpenApiResponse(description="Parámetro de filtro inválido."),
            401: OpenApiResponse(description="No autenticado."),
            403: OpenApiResponse(description="Sin permiso para consultar preguntas."),
        },
    ),
    post=extend_schema(
        tags=["Banco de preguntas"],
        summary="Crear una pregunta",
        description="Registra una nueva pregunta con sus opciones de respuesta. Requiere permiso `PREGUNTAS.CREAR`.",
        responses={
            201: PreguntaSerializer,
            400: OpenApiResponse(description="Datos de pregunta u opciones inválidos."),
            401: OpenApiResponse(description="No autenticado."),
            403: OpenApiResponse(description="Sin permiso para crear preguntas."),
        },
    ),
)
class ListaPreguntasView(generics.ListCreateAPIView):
    serializer_class = PreguntaSerializer
    permission_classes = [IsAuthenticated, HasModulePermission]
    filter_backends = [SearchFilter]
    search_fields = ["enunciado", "texto_base"]
    pagination_class = PaginacionPreguntas
    required_permissions = {
        "list": ("preguntas", "ver"),
        "create": ("preguntas", "crear"),
    }
    permiso_requerido = "PREGUNTAS.GESTIONAR"

    def get_queryset(self):
        queryset = Pregunta.objects.select_related(
            "categoria", "creado_por"
        ).prefetch_related("opciones")
        categoria = self.request.query_params.get("categoria")
        tipo = self.request.query_params.get("tipo")
        estado = self.request.query_params.get("estado")
        if categoria:
            if not categoria.isdecimal():
                raise ValidationError(
                    {"categoria": "El filtro categoría debe ser un identificador numérico."}
                )
            queryset = queryset.filter(categoria_id=categoria)
        if tipo:
            if tipo not in {"MULTIPLE", "VERDADERO_FALSO"}:
                raise ValidationError(
                    {"tipo": "El filtro tipo debe ser MULTIPLE o VERDADERO_FALSO."}
                )
            queryset = queryset.filter(tipo=tipo)
        if estado:
            estados = {valor.lower(): valor for valor in EstadoContenido.values}
            valor_estado = estados.get(estado.lower())
            if valor_estado is None:
                raise ValidationError(
                    {"estado": "El filtro estado debe ser Activo o Inactivo."}
                )
            queryset = queryset.filter(estado=valor_estado)
        return filtrar_por_alcance(
            queryset,
            self.request.user,
            permiso_de_vista(self.request, self),
            "creado_por",
            request=self.request,
        )


@extend_schema_view(
    get=extend_schema(
        tags=["Banco de preguntas"],
        summary="Consultar detalle de una pregunta",
        responses={
            200: PreguntaSerializer,
            401: OpenApiResponse(description="No autenticado."),
            403: OpenApiResponse(description="Sin permiso para ver la pregunta."),
            404: OpenApiResponse(description="Pregunta no encontrada o fuera de alcance."),
        },
    ),
    patch=extend_schema(
        tags=["Banco de preguntas"],
        summary="Actualizar una pregunta autorizada",
        description=(
            "Actualiza parcialmente una pregunta (enunciado, puntaje, retroalimentación, estado u opciones). "
            "Requiere permiso `PREGUNTAS.EDITAR`."
        ),
        responses={
            200: PreguntaSerializer,
            400: OpenApiResponse(description="Datos inválidos."),
            401: OpenApiResponse(description="No autenticado."),
            403: OpenApiResponse(description="Sin permiso para editar preguntas."),
            404: OpenApiResponse(description="Pregunta no encontrada o fuera de alcance."),
        },
    ),
    put=extend_schema(
        tags=["Banco de preguntas"],
        summary="Reemplazar una pregunta autorizada",
        responses={
            200: PreguntaSerializer,
            400: OpenApiResponse(description="Datos inválidos."),
            401: OpenApiResponse(description="No autenticado."),
            403: OpenApiResponse(description="Sin permiso para editar preguntas."),
            404: OpenApiResponse(description="Pregunta no encontrada."),
        },
    ),
    delete=extend_schema(
        tags=["Banco de preguntas"],
        summary="Desactivar una pregunta",
        responses={
            204: OpenApiResponse(description="Pregunta desactivada."),
            401: OpenApiResponse(description="No autenticado."),
            403: OpenApiResponse(description="Sin permiso para desactivar preguntas."),
            404: OpenApiResponse(description="Pregunta no encontrada."),
        },
    ),
)
class DetallePreguntaView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PreguntaSerializer
    permission_classes = [IsAuthenticated, HasModulePermission]
    required_permissions = {
        "retrieve": ("preguntas", "ver"),
        "update": ("preguntas", "editar"),
        "destroy": ("preguntas", "desactivar"),
    }

    def get_queryset(self):
        queryset = Pregunta.objects.select_related(
            "categoria", "creado_por"
        ).prefetch_related("opciones")
        return filtrar_por_alcance(
            queryset,
            self.request.user,
            permiso_de_vista(self.request, self),
            "creado_por",
            request=self.request,
        )

    def perform_destroy(self, instance):
        instance.estado = EstadoContenido.INACTIVO
        instance.save(update_fields=["estado"])
