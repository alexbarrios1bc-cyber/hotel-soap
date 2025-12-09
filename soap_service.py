from spyne import Application, rpc, ServiceBase, Integer, Unicode, Array
from spyne.protocol.soap import Soap11
from spyne.server.wsgi import WsgiApplication
from bson import ObjectId

# Importamos las colecciones de tu proyecto
from config import users_col, rooms_col, reservations_col


# ================================
#  SERVICIO SOAP
# ================================
class HotelService(ServiceBase):

    # ----------------------------------------
    # LISTAR HABITACIONES
    # ----------------------------------------
    @rpc(_returns=Array(Unicode))
    def listarHabitaciones(ctx):
        habitaciones = rooms_col.find()
        lista = []
        for h in habitaciones:
            lista.append(
                f"ID: {str(h.get('_id'))}, "
                f"Número: {h.get('numero')}, "
                f"Tipo: {h.get('tipo')}, "
                f"Precio: {h.get('precio')}, "
                f"Adultos: {h.get('adultos')}, "
                f"Niños: {h.get('ninos')}"
            )
        return lista

    # ----------------------------------------
    # CONSULTAR UNA HABITACIÓN POR ID
    # ----------------------------------------
    @rpc(Unicode, _returns=Unicode)
    def obtenerHabitacion(ctx, habitacion_id):
        try:
            hab = rooms_col.find_one({"_id": ObjectId(habitacion_id)})
        except:
            return "ID inválido"

        if not hab:
            return "Habitación no encontrada"

        return (f"Habitación {hab.get('numero')} - Tipo: {hab.get('tipo')}, "
                f"Precio: {hab.get('precio')}, Descripción: {hab.get('descripcion')}")

    # ----------------------------------------
    # LISTAR RESERVAS ACTIVAS
    # ----------------------------------------
    @rpc(_returns=Array(Unicode))
    def listarReservasActivas(ctx):
        reservas = reservations_col.find({"estado": {"$ne": "cancelada"}})
        lista = []
        for r in reservas:
            lista.append(
                f"Reserva: {r.get('numero_reserva')} | Usuario: {r.get('user_id')} | "
                f"Check-in: {r.get('fecha_checkin')} | Check-out: {r.get('fecha_checkout')}"
            )
        return lista

    # ----------------------------------------
    # OBTENER DETALLE DE RESERVA
    # ----------------------------------------
    @rpc(Unicode, _returns=Unicode)
    def obtenerReserva(ctx, numero_reserva):
        reserva = reservations_col.find_one({"numero_reserva": numero_reserva})

        if not reserva:
            return "Reserva no encontrada"

        return (
            f"Número: {reserva.get('numero_reserva')}, "
            f"Cliente: {reserva.get('user_id')}, "
            f"Check-in: {reserva.get('fecha_checkin')}, "
            f"Check-out: {reserva.get('fecha_checkout')}, "
            f"Noches: {reserva.get('noches')}, "
            f"Total: {reserva.get('precio_total')}"
        )

    # ----------------------------------------
    # BUSCAR USUARIO
    # ----------------------------------------
    @rpc(Unicode, _returns=Unicode)
    def obtenerUsuario(ctx, user_id):
        try:
            user = users_col.find_one({"_id": ObjectId(user_id)})
        except:
            return "ID inválido"

        if not user:
            return "Usuario no encontrado"

        return (f"Nombre: {user.get('nombre')}, Teléfono: {user.get('telefono')}, "
                f"Correo: {user.get('correo')}, Rol: {user.get('rol', 'cliente')}")


# ================================
# CONFIGURACIÓN DEL SERVICIO SOAP
# ================================
soap_app = Application(
    [HotelService],
    tns="hotel.soap.service",
    in_protocol=Soap11(validator="lxml"),
    out_protocol=Soap11()
)

soap_service = WsgiApplication(soap_app)


# ================================
# EJECUTAR SERVICIO SOAP
# ================================
if __name__ == "__main__":
    from wsgiref.simple_server import make_server
    print("Servicio SOAP corriendo en http://127.0.0.1:8000/?wsdl")
    server = make_server("127.0.0.1", 8000, soap_service)
    server.serve_forever()
