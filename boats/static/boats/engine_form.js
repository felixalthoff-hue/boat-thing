// Shows only what is needed: the chosen make's models, and the typed-in fields
// (plus engine details) only when the engine isn't in the list.
const make = document.getElementById("id_make_choice");
const model = document.getElementById("id_model_choice");
const allGroups = [...model.querySelectorAll("optgroup")];
const other = model.querySelector('option[value="other"]');

// Each field sits in its own paragraph, which is what gets hidden
const show = (name, visible) => {
  document.getElementById(`id_${name}`).closest("p").hidden = !visible;
};

function update() {
  const chosen = model.value;
  // Removing groups (not hiding them) also works in Safari
  allGroups.forEach((group) => group.remove());
  const group = allGroups.find((g) => g.label === make.value);
  if (group) model.insertBefore(group, other);
  model.value = [...model.options].some((o) => o.value === chosen) ? chosen : "";

  const listed = model.value.includes("|");
  show("make_other", make.value === "other");
  show("model_choice", Boolean(group));
  show("model_other", make.value === "other" || model.value === "other");
  ["mounting", "fuel", "stroke", "schedule"].forEach((name) => show(name, !listed));
  // A hidden field must not be required, or the browser refuses to save
  ["mounting", "fuel", "stroke"].forEach((name) => {
    document.getElementById(`id_${name}`).required = !listed;
  });
}

make.addEventListener("change", update);
model.addEventListener("change", update);
update();
