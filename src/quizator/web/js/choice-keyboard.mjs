export function setupChoiceKeyboard(choices, { shortcutsEnabled, questionActive }) {
  function buttons() {
    return [...choices.querySelectorAll(".choice:not(:disabled)")];
  }

  function focusChoice(button) {
    for (const choice of buttons()) choice.tabIndex = choice === button ? 0 : -1;
    button.focus();
  }

  choices.addEventListener("focusin", (event) => {
    if (event.target.matches(".choice:not(:disabled)")) {
      for (const choice of buttons()) choice.tabIndex = choice === event.target ? 0 : -1;
    }
  });

  choices.addEventListener("keydown", (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
    const directions = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
    const direction = directions[event.key];
    if (!direction) return;
    const available = buttons();
    const index = available.indexOf(event.target);
    if (index < 0) return;
    event.preventDefault();
    focusChoice(available[(index + direction + available.length) % available.length]);
  });

  document.addEventListener("keydown", (event) => {
    if (!questionActive() || !shortcutsEnabled() || event.defaultPrevented || event.repeat || event.isComposing
      || event.altKey || event.ctrlKey || event.metaKey
      || document.querySelector("dialog[open]")
      || event.target.closest("input, textarea, select, [contenteditable]:not([contenteditable='false'])")) return;
    const index = event.key.toLowerCase().charCodeAt(0) - 97;
    if (event.key.length !== 1 || index < 0 || index > 3) return;
    const button = buttons()[index];
    if (!button) return;
    event.preventDefault();
    focusChoice(button);
    button.click();
  });
}
