document.addEventListener("DOMContentLoaded", function() {
    console.log("JS admin cargado");

    // Confirmar eliminación
    const deleteButtons = document.querySelectorAll(".delete-room");
    deleteButtons.forEach(btn => {
        btn.addEventListener("click", function(event){
            if(!confirm("¿Seguro que deseas eliminar esta habitación?")){
                event.preventDefault();
            }
        });
    });
});
