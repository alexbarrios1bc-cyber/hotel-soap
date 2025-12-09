from config import rooms_col
from bson import ObjectId

class Room:
    @staticmethod
    def create_room(numero, tipo, precio_noche, capacidad_adultos, capacidad_ninos, descripcion):
        room = {
            "numero": numero,
            "tipo": tipo,
            "precio_noche": precio_noche,
            "capacidad_adultos": capacidad_adultos,
            "capacidad_ninos": capacidad_ninos,
            "descripcion": descripcion,
            "disponible": True
        }
        return rooms_col.insert_one(room)

    @staticmethod
    def get_all_rooms():
        return list(rooms_col.find())

    @staticmethod
    def find_by_numero(numero):
        return rooms_col.find_one({"numero": numero})

    @staticmethod
    def find_by_id(room_id):
        return rooms_col.find_one({"_id": room_id})

    @staticmethod
    def update_room(room_id, numero, tipo, precio_noche, capacidad_adultos, capacidad_ninos, descripcion):
        return rooms_col.update_one(
            {"_id": room_id},
            {"$set": {
                "numero": numero,
                "tipo": tipo,
                "precio_noche": precio_noche,
                "capacidad_adultos": capacidad_adultos,
                "capacidad_ninos": capacidad_ninos,
                "descripcion": descripcion
            }}
        )

    @staticmethod
    def delete_room(room_id):
        return rooms_col.delete_one({"_id": room_id})
