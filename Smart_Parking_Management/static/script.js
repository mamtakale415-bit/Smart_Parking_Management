// Set date inputs to today as a convenient default.
document.addEventListener("DOMContentLoaded", () => {
  const today = new Date();
  const localDate = new Date(today.getTime() - today.getTimezoneOffset() * 60000)
    .toISOString().slice(0, 10);
  document.querySelectorAll('input[type="date"]').forEach(input => {
    input.min = localDate;
    if (!input.value) input.value = localDate;
  });
});
