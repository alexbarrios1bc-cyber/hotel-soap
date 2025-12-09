from config import reservations_col

class Reservation:
    @staticmethod
    def create_reservation(data):
        return reservations_col.insert_one(data)

    @staticmethod
    def get_all_reservations():
        return list(reservations_col.find())

    @staticmethod
    def find_by_numero(numero):
        return reservations_col.find_one({"numero_reserva": numero})

    @staticmethod
    def get_by_user(user_id):
        return list(reservations_col.find({"user_id": user_id}))

    @staticmethod
    def update_status(numero_reserva, estado):
        return reservations_col.update_one(
            {"numero_reserva": numero_reserva},
            {"$set": {"estado": estado}}
        )
