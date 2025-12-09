// Funciones para clientes

document.addEventListener("DOMContentLoaded", function() {
    console.log("JS cliente cargado");

    const checkin = document.querySelector("input[name='checkin']");
    const checkout = document.querySelector("input[name='checkout']");
    const nochesInput = document.querySelector("input[name='noches']");
    const precioTotalInput = document.querySelector("input[name='precio_total']");
    const habitacionSelect = document.querySelector("select[name='habitacion']");

    function calcularNoches() {
        if(checkin.value && checkout.value){
            const date1 = new Date(checkin.value);
            const date2 = new Date(checkout.value);
            const diffTime = date2 - date1;
            const diffDays = diffTime / (1000 * 60 * 60 * 24);
            if(diffDays > 0){
                nochesInput.value = diffDays;
                actualizarPrecio();
            } else {
                nochesInput.value = 0;
                precioTotalInput.value = 0;
            }
        }
    }

    function actualizarPrecio() {
        const selectedOption = habitacionSelect.selectedOptions[0];
        const precioPorNoche = parseFloat(selectedOption.text.split('$')[1]) || 0;
        const total = precioPorNoche * parseInt(nochesInput.value || 0);
        precioTotalInput.value = total;
    }

    checkin.addEventListener("change", calcularNoches);
    checkout.addEventListener("change", calcularNoches);
    habitacionSelect.addEventListener("change", actualizarPrecio);
});
