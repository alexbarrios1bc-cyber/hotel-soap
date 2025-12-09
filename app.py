from flask import Flask, render_template, request, redirect, url_for, session, flash, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
import os
import uuid
from models.user import User
from models.room import Room
from models.reservation import Reservation
from bson import ObjectId
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from datetime import datetime

# Importa tus colecciones desde config.py
from config import users_col, rooms_col, reservations_col

app = Flask(__name__)
app.secret_key = "supersecretkey"  # cambia esto por algo seguro

# Carpeta para guardar XML y PDFs
XML_FOLDER = "xml_reports"
os.makedirs(XML_FOLDER, exist_ok=True)

# -----------------------
# Helpers
# -----------------------
def find_user_by_anyid(user_id):
    """Intenta resolver user_id a un documento de user.
    Acepta ObjectId en string, ObjectId, o busca por otros campos si es necesario."""
    if not user_id:
        return None
    # Si ya es ObjectId
    if isinstance(user_id, ObjectId):
        return users_col.find_one({"_id": user_id})
    # intentar convertir de string a ObjectId
    try:
        return users_col.find_one({"_id": ObjectId(user_id)})
    except Exception:
        pass
    # fallback: intentar buscar por username o por campo 'id' si existe
    user = users_col.find_one({"username": user_id})
    if user:
        return user
    user = users_col.find_one({"id": user_id})
    if user:
        return user
    # si todo falla, intentar buscar por correo (por si guardaste eso)
    user = users_col.find_one({"correo": user_id})
    return user

def room_field(room_doc, *keys, default=None):
    """Devuelve el primer valor existente en room_doc para las keys dadas."""
    if not room_doc:
        return default
    for k in keys:
        if k in room_doc and room_doc[k] is not None:
            return room_doc[k]
    return default

# =======================
# RUTAS GENERALES
# =======================
@app.route('/')
def index():
    return render_template("index.html")

# =======================
# REGISTRO DE USUARIOS
# =======================
@app.route('/register', methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        nombre = request.form["nombre"]
        telefono = request.form["telefono"]
        correo = request.form["correo"]

        if User.find_by_username(username):
            flash("El usuario ya existe")
            return redirect(url_for("register"))

        User.create_user(username, password, nombre, telefono, correo)
        flash("Registro exitoso")
        return redirect(url_for("login"))

    return render_template("register.html")

# =======================
# LOGIN
# =======================
@app.route('/login', methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.find_by_username(username)
        if user and User.check_password(user, password):
            session["user_id"] = str(user["_id"])
            session["rol"] = user.get("rol", "cliente")
            flash("Login exitoso")
            if user.get("rol") == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("index"))
        flash("Usuario o contraseña incorrectos")
        return redirect(url_for("login"))
    return render_template("login.html")

# =======================
# LOGOUT
# =======================
@app.route('/logout')
def logout():
    session.clear()
    flash("Has cerrado sesión")
    return redirect(url_for("index"))

# =======================
# PANEL ADMIN
# =======================
@app.route('/admin')
def admin_dashboard():
    if session.get("rol") != "admin":
        flash("Acceso no autorizado")
        return redirect(url_for("login"))

    rooms = Room.get_all_rooms()
    reservations = Reservation.get_all_reservations()
    return render_template("admin_dashboard.html", rooms=rooms, reservations=reservations)

# =======================
# CRUD HABITACIONES
# =======================
@app.route('/admin/rooms', methods=["GET", "POST"])
def rooms_crud():
    if session.get("rol") != "admin":
        flash("Acceso no autorizado")
        return redirect(url_for("login"))

    if request.method == "POST":
        numero = request.form["numero"]
        tipo = request.form["tipo"]
        precio = float(request.form["precio"])
        adultos = int(request.form["adultos"])
        ninos = int(request.form["ninos"])
        descripcion = request.form["descripcion"]
        Room.create_room(numero, tipo, precio, adultos, ninos, descripcion)
        flash("Habitación agregada")
        return redirect(url_for("rooms_crud"))

    rooms = Room.get_all_rooms()
    return render_template("rooms_crud.html", rooms=rooms)

# =======================
# RESERVACIONES CLIENTE
# =======================
@app.route('/reservations', methods=["GET", "POST"])
def reservations():
    if not session.get("user_id"):
        flash("Debes iniciar sesión")
        return redirect(url_for("login"))

    rooms = Room.get_all_rooms()

    if request.method == "POST":
        # calcular noches
        try:
            fecha_in = datetime.strptime(request.form["checkin"], "%Y-%m-%d")
            fecha_out = datetime.strptime(request.form["checkout"], "%Y-%m-%d")
            noches = (fecha_out - fecha_in).days
            if noches <= 0:
                flash("La fecha de check-out debe ser posterior al check-in")
                return redirect(url_for("reservations"))
        except Exception:
            flash("Formato de fecha inválido")
            return redirect(url_for("reservations"))

        # obtener habitación (intenta por _id, si no por numero)
        habitacion_val = request.form["habitacion"]
        room = None
        # intentar como ObjectId si el valor parece un ObjectId
        try:
            room = rooms_col.find_one({"_id": ObjectId(habitacion_val)})
        except Exception:
            room = None

        if not room:
            # intentar por campo 'numero' (puede ser string o int)
            room = rooms_col.find_one({"numero": habitacion_val}) or rooms_col.find_one({"numero": int(habitacion_val)}) if habitacion_val.isdigit() else rooms_col.find_one({"numero": habitacion_val})

        if not room:
            flash("Habitación no encontrada")
            return redirect(url_for("reservations"))

        # determinar precio por noche (intentar varios nombres)
        precio_noche = room_field(room, "precio_noche", "precio", "price", default=0.0)
        try:
            precio_noche = float(precio_noche)
        except Exception:
            precio_noche = 0.0

        precio_total = precio_noche * noches

        data = {
            "user_id": session["user_id"],
            "habitaciones": [str(room.get("_id") if room.get("_id") else room.get("numero"))],
            "fecha_checkin": request.form["checkin"],
            "fecha_checkout": request.form["checkout"],
            "noches": noches,
            "adultos": int(request.form["adultos"]),
            "ninos": int(request.form["ninos"]),
            "servicios_adicionales": request.form.getlist("servicios"),
            "pago": {
                "metodo": request.form["metodo_pago"],
                "nombre_tarjeta": request.form.get("nombre_tarjeta", ""),
                "ultimos_4_digitos": request.form.get("ultimos_4_digitos", "")
            },
            "politicas": {
                "cancelacion": "48 horas antes",
                "reembolso": "50% si cancela tarde",
                "checkin": "15:00",
                "checkout": "12:00",
                "reglas": ["No fumar", "No mascotas"]
            },
            "numero_reserva": "RES" + str(uuid.uuid4())[:8],
            "precio_total": precio_total,
            "estado": "confirmada"
        }

        Reservation.create_reservation(data)
        flash(f"Reserva creada. Número: {data['numero_reserva']}")
        return redirect(url_for("reservations"))

    return render_template("reservations.html", rooms=rooms)

# =======================
# GENERAR XML DE RESERVAS
# =======================
@app.route('/download_xml/<numero>')
def download_xml(numero):
    from xml.etree.ElementTree import Element, SubElement, ElementTree
    reserva = Reservation.find_by_numero(numero)
    if not reserva:
        flash("Reserva no encontrada")
        return redirect(url_for("admin_dashboard"))

    root = Element('reservacion')
    SubElement(root, 'numero').text = reserva.get("numero_reserva", "")
    SubElement(root, 'usuario').text = reserva.get("user_id", "")
    SubElement(root, 'fecha_checkin').text = reserva.get("fecha_checkin", "")
    SubElement(root, 'fecha_checkout').text = reserva.get("fecha_checkout", "")
    SubElement(root, 'precio_total').text = str(reserva.get("precio_total", ""))

    ruta = os.path.join(XML_FOLDER, f"{reserva['numero_reserva']}.xml")
    tree = ElementTree(root)
    tree.write(ruta, encoding="utf-8", xml_declaration=True)

    return send_from_directory(XML_FOLDER, f"{reserva['numero_reserva']}.xml", as_attachment=True)

# =======================
# ELIMINAR HABITACIÓN
# =======================
@app.route('/admin/rooms/delete/<room_id>')
def delete_room(room_id):
    if session.get("rol") != "admin":
        flash("Acceso no autorizado")
        return redirect(url_for("login"))
    
    Room.delete_room(ObjectId(room_id))
    flash("Habitación eliminada")
    return redirect(url_for("rooms_crud"))

# =======================
# EDITAR HABITACIÓN
# =======================
@app.route('/admin/rooms/edit/<room_id>', methods=["GET", "POST"])
def edit_room(room_id):
    if session.get("rol") != "admin":
        flash("Acceso no autorizado")
        return redirect(url_for("login"))

    room = Room.find_by_id(ObjectId(room_id))
    if request.method == "POST":
        numero = request.form["numero"]
        tipo = request.form["tipo"]
        precio = float(request.form["precio"])
        adultos = int(request.form["adultos"])
        ninos = int(request.form["ninos"])
        descripcion = request.form["descripcion"]

        Room.update_room(ObjectId(room_id), numero, tipo, precio, adultos, ninos, descripcion)
        flash("Habitación actualizada")
        return redirect(url_for("rooms_crud"))

    return render_template("edit_room.html", room=room)

# =======================
# VER Y CANCELAR RESERVAS DEL CLIENTE
# =======================
@app.route('/my_reservations')
def my_reservations():
    if not session.get("user_id"):
        flash("Debes iniciar sesión")
        return redirect(url_for("login"))

    user_id = session["user_id"]
    reservations = Reservation.get_by_user(user_id)
    rooms = list(rooms_col.find())
    return render_template("my_reservations.html", reservations=reservations, rooms=rooms)

@app.route('/cancel_reservation/<numero>')
def cancel_reservation(numero):
    if not session.get("user_id"):
        flash("Debes iniciar sesión")
        return redirect(url_for("login"))

    reservation = Reservation.find_by_numero(numero)
    if not reservation or reservation.get("user_id") != session["user_id"]:
        flash("Reserva no encontrada o acceso denegado")
        return redirect(url_for("my_reservations"))

    Reservation.update_status(numero, "cancelada")
    flash(f"Reserva {numero} cancelada")
    return redirect(url_for("my_reservations"))

# =======================
# DESCARGAR PDF (CLIENTE SIMPLE)
# =======================
@app.route('/download_pdf/<numero>')
def download_pdf(numero):
    reserva = Reservation.find_by_numero(numero)
    if not reserva:
        flash("Reserva no encontrada")
        return redirect(url_for("my_reservations"))
    
    # obtener nombre usuario si es posible
    user = find_user_by_anyid(reserva.get("user_id"))
    nombre_usuario = user.get("nombre") if user else "Cliente"

    pdf_path = os.path.join(XML_FOLDER, f"{numero}.pdf")
    c = canvas.Canvas(pdf_path, pagesize=letter)
    
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 750, "Comprobante de Reservación")

    c.setFont("Helvetica", 12)
    y = 710
    data = [
        f"Número de reserva: {reserva.get('numero_reserva','')}",
        f"Cliente: {nombre_usuario}",
        f"Check-in: {reserva.get('fecha_checkin','')}",
        f"Check-out: {reserva.get('fecha_checkout','')}",
        f"Noches: {reserva.get('noches',0)}",
        f"Adultos: {reserva.get('adultos',0)}",
        f"Niños: {reserva.get('ninos',0)}",
        f"Precio total: ${reserva.get('precio_total',0)}",
        f"Estado: {reserva.get('estado','')}"
    ]

    for line in data:
        c.drawString(50, y, line)
        y -= 25

    c.save()

    return send_from_directory(XML_FOLDER, f"{numero}.pdf", as_attachment=True)

# =======================
# DESCARGAR PDF ADMIN DETALLADO
# =======================
@app.route('/xml_to_pdf/<numero>')
def xml_to_pdf(numero):
    reserva = Reservation.find_by_numero(numero)
    if not reserva:
        flash("Reserva no encontrada")
        return redirect(url_for("admin_dashboard"))

    user = find_user_by_anyid(reserva.get("user_id"))
    nombre_usuario = user.get("nombre") if user else "Desconocido"

    pdf_path = os.path.join(XML_FOLDER, f"{numero}_xml.pdf")
    c = canvas.Canvas(pdf_path, pagesize=letter)

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 760, "Reporte Completo de Reservación (Administrador)")

    c.setFont("Helvetica", 12)
    y = 720

    detalle = [
        f"Número de reservación: {reserva.get('numero_reserva','')}",
        f"ID del Usuario: {reserva.get('user_id','')}",
        f"Nombre del Cliente: {nombre_usuario}",
        "",
        "------ Detalles de la Reserva ------",
        f"Check-in: {reserva.get('fecha_checkin','')}",
        f"Check-out: {reserva.get('fecha_checkout','')}",
        f"Noches: {reserva.get('noches',0)}",
        f"Adultos: {reserva.get('adultos',0)}",
        f"Niños: {reserva.get('ninos',0)}",
        "",
        "------ Habitación reservada ------",
        f"Habitación: {', '.join(reserva.get('habitaciones',[]))}",
        "",
        "------ Servicios adicionales ------",
        f"{', '.join(reserva.get('servicios_adicionales',[])) if reserva.get('servicios_adicionales') else 'Ninguno'}",
        "",
        "------ Pago ------",
        f"Método: {reserva.get('pago',{}).get('metodo','')}",
        f"Nombre en tarjeta: {reserva.get('pago',{}).get('nombre_tarjeta','')}",
        f"Últimos 4 dígitos: {reserva.get('pago',{}).get('ultimos_4_digitos','')}",
        "",
        f"Precio total: ${reserva.get('precio_total',0)}",
        "",
        f"Estado actual: {reserva.get('estado','')}"
    ]

    for line in detalle:
        c.drawString(50, y, line)
        y -= 22
        if y < 50:
            c.showPage()
            c.setFont("Helvetica", 12)
            y = 750

    c.save()
    return send_from_directory(XML_FOLDER, f"{numero}_xml.pdf", as_attachment=True)

# =======================
# DESCARGAR PDF DEL CLIENTE (ESTILADO)
# =======================
@app.route('/cliente_pdf/<numero>')
def cliente_pdf(numero):
    if not session.get("user_id"):
        flash("Debes iniciar sesión")
        return redirect(url_for("login"))

    reserva = Reservation.find_by_numero(numero)
    if not reserva:
        flash("Reserva no encontrada")
        return redirect(url_for("my_reservations"))

    # Validar que la reserva pertenece al cliente
    if reserva.get("user_id") != session["user_id"]:
        flash("No puedes descargar reservas de otro usuario")
        return redirect(url_for("my_reservations"))

    user = find_user_by_anyid(reserva.get("user_id"))

    pdf_path = os.path.join(XML_FOLDER, f"{numero}_cliente.pdf")
    c = canvas.Canvas(pdf_path, pagesize=letter)

    # ---------- TÍTULO ----------
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, 760, "Comprobante de Reservación - Cliente")

    c.setFont("Helvetica", 12)
    y = 720

    datos_cliente = [
        f"ID de Cliente: {user.get('_id') if user else reserva.get('user_id')}",
        f"Nombre: {user.get('nombre') if user else 'Desconocido'}",
        f"Teléfono: {user.get('telefono') if user else ''}",
        f"Correo: {user.get('correo') if user else ''}",
        "",
        "------ Detalles de la Reservación ------",
        f"Número de Reserva: {reserva.get('numero_reserva','')}",
        f"Habitación: {', '.join(reserva.get('habitaciones',[]))}",
        f"Check-in: {reserva.get('fecha_checkin','')}",
        f"Check-out: {reserva.get('fecha_checkout','')}",
        f"Noches: {reserva.get('noches',0)}",
        f"Adultos: {reserva.get('adultos',0)}",
        f"Niños: {reserva.get('ninos',0)}",
        "",
        "------ Servicios Adicionales ------",
        f"{', '.join(reserva.get('servicios_adicionales',[])) if reserva.get('servicios_adicionales') else 'Ninguno'}",
        "",
        f"Precio Total: ${reserva.get('precio_total',0)}",
        f"Estado: {reserva.get('estado','')}",
    ]

    for line in datos_cliente:
        c.drawString(50, y, line)
        y -= 22
        if y < 50:
            c.showPage()
            c.setFont("Helvetica", 12)
            y = 750

    c.save()
    return send_from_directory(XML_FOLDER, f"{numero}_cliente.pdf", as_attachment=True)

# =======================
# ESTADO DE HABITACIONES (ADMIN) — con nombre del cliente y datos de room
# =======================
@app.route("/admin/habitaciones_estado")
def habitaciones_estado():
    if session.get("rol") != "admin":
        flash("Acceso no autorizado")
        return redirect(url_for("login"))

    # obtener todas las habitaciones
    habitaciones = list(rooms_col.find())

    # obtener reservas no canceladas
    reservas_activas = list(reservations_col.find({"estado": {"$ne": "cancelada"}}))

    # mapa habitación (_id string o numero) -> nombre del cliente
    ocupantes = {}  # ejemplo: {"66ab12f": "Juan Pérez"}

    for r in reservas_activas:
        # resolver user
        user = find_user_by_anyid(r.get("user_id"))
        nombre = user.get("nombre") if user else "Desconocido"

        for hab in r.get("habitaciones", []):
            # almacenar como string (puede ser ObjectId en string o número)
            ocupantes[str(hab)] = nombre

    # construir listas con información completa (tomando datos reales desde rooms_col)
    ocupadas = []
    libres = []

    for h in habitaciones:
        hid = str(h.get("_id"))
        numero = room_field(h, "numero", "room_number", default=str(h.get("_id")))
        tipo = room_field(h, "tipo", "type", default="No asignado")
        descripcion = room_field(h, "descripcion", "description", "desc", default="No disponible")
        precio = room_field(h, "precio", "precio_noche", "price", default=0)

        if hid in ocupantes or str(numero) in ocupantes:
            ocupadas.append({
                "numero": numero,
                "tipo": tipo,
                "descripcion": descripcion,
                "precio": precio,
                "cliente": ocupantes.get(hid) or ocupantes.get(str(numero)) or "Desconocido"
            })
        else:
            libres.append({
                "numero": numero,
                "tipo": tipo,
                "descripcion": descripcion,
                "precio": precio,
                "cliente": "-"
            })

    return render_template("admin_habitaciones_estado.html", ocupadas=ocupadas, libres=libres)

# =======================
if __name__ == "__main__":
    import os
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
