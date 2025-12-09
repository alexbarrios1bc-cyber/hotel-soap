from pymongo import MongoClient

# Conexión a MongoDB local (puedes cambiar el URI si usas Mongo Atlas)
client = MongoClient("mongodb://localhost:27017/")
db = client["Reserva_hoteles"]

# Colecciones
users_col = db["users"]
rooms_col = db["rooms"]
reservations_col = db["reservations"]
