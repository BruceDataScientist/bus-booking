// Keep the seat count and fare responsive; the server enforces the same limit.
document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("#seat-hold-form");
  if (!form) return;

  const maxSeats = Number(form.dataset.maxSeats || 6);
  const fare = Number(document.querySelector("#seat-fare").dataset.fare || 0);
  const checkboxes = [...document.querySelectorAll(".seat-checkbox:not(:disabled)")];
  const countOutput = document.querySelector("#selected-count");
  const totalOutput = document.querySelector("#total-fare");
  const limitMessage = document.querySelector("#seat-limit-message");

  function updateSeatSummary(changedCheckbox = null) {
    const selected = checkboxes.filter((checkbox) => checkbox.checked);
    if (selected.length > maxSeats && changedCheckbox) {
      changedCheckbox.checked = false;
      limitMessage.textContent = `You can choose up to ${maxSeats} seats.`;
    } else {
      limitMessage.textContent = "";
    }

    const currentSelection = checkboxes.filter((checkbox) => checkbox.checked);
    currentSelection.forEach((checkbox) => {
      const card = checkbox.closest(".seat-option");
      const passengerFields = card.querySelector(".passenger-fields");
      card.classList.add("seat-selected");
      passengerFields.hidden = false;
      passengerFields.querySelectorAll("input, select").forEach((field) => { field.required = true; });
    });

    checkboxes.filter((checkbox) => !checkbox.checked).forEach((checkbox) => {
      const card = checkbox.closest(".seat-option");
      const passengerFields = card.querySelector(".passenger-fields");
      card.classList.remove("seat-selected");
      passengerFields.hidden = true;
      passengerFields.querySelectorAll("input, select").forEach((field) => {
        field.required = false;
        field.value = "";
      });
    });

    countOutput.textContent = currentSelection.length;
    totalOutput.textContent = (currentSelection.length * fare).toFixed(2);
  }

  checkboxes.forEach((checkbox) => checkbox.addEventListener("change", () => updateSeatSummary(checkbox)));
  form.addEventListener("submit", (event) => {
    if (checkboxes.filter((checkbox) => checkbox.checked).length === 0) {
      event.preventDefault();
      limitMessage.textContent = "Choose at least one seat to continue.";
    }
  });
  updateSeatSummary();
});
