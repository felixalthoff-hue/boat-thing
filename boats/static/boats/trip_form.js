// Ticking "total engine hours" fills the field with the engine's current total,
// ready to be adjusted. Unticking empties it again.
document.querySelectorAll("input[data-total]").forEach((box) => {
  const field = document.getElementById(box.dataset.hours);
  const label = document.querySelector(`label[for="${field.id}"]`);

  box.addEventListener("change", () => {
    field.value = box.checked ? box.dataset.total : "";
    label.textContent = box.checked ? "Total engine hours (optional):" : "Hours run (optional):";
  });
});
