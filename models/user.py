from config import users_col
from werkzeug.security import generate_password_hash, check_password_hash
from bson import ObjectId

class User:

    @staticmethod
    def create_user(username, password, nombre, telefono, correo, rol="cliente"):
        password_hash = generate_password_hash(password)
        user = {
            "username": username,
            "password_hash": password_hash,
            "nombre": nombre,
            "telefono": telefono,
            "correo": correo,
            "rol": rol
        }
        return users_col.insert_one(user)
    
    @staticmethod
    def find_by_username(username):
        return users_col.find_one({"username": username})
    
    @staticmethod
    def check_password(user, password):
        return check_password_hash(user["password_hash"], password)

    # 🔹 Necesario para sacar datos del usuario desde el PDF o reservas
    @staticmethod
    def find_by_id(user_id):
        return users_col.find_one({"_id": ObjectId(user_id)})

    # 🔹 Útil para login si deseas un método directo
    @staticmethod
    def find_by_credentials(username, password):
        user = users_col.find_one({"username": username})
        if user and check_password_hash(user["password_hash"], password):
            return user
        return None
