import assert from "node:assert/strict";
import test from "node:test";

import { setupChoiceKeyboard } from "../src/quizator/web/js/choice-keyboard.mjs";

function harness(count = 4) {
  const handlers = {};
  const state = { active: true, enabled: true, dialog: false };
  const buttons = Array.from({ length: count }, (_, index) => ({
    tabIndex: index === 0 ? 0 : -1,
    clicked: 0,
    focus() { state.focused = this; },
    click() { this.clicked += 1; },
    matches() { return true; },
    closest() { return null; },
  }));
  const choices = {
    querySelectorAll: () => buttons,
    addEventListener: (type, handler) => { handlers[type] = handler; },
  };
  globalThis.document = {
    addEventListener: (type, handler) => { handlers.document = handler; },
    querySelector: () => state.dialog,
  };
  setupChoiceKeyboard(choices, {
    shortcutsEnabled: () => state.enabled,
    questionActive: () => state.active,
  });
  function key(key, overrides = {}) {
    const event = {
      key, target: buttons[0], preventDefault() { this.defaultPrevented = true; }, ...overrides,
    };
    handlers.document(event);
    return event;
  }
  return { buttons, handlers, key, state };
}

test("letter shortcuts activate the displayed choice, including uppercase, but not unavailable choices", () => {
  const { buttons, key, state } = harness(2);
  assert.equal(key("B", { shiftKey: true }).defaultPrevented, true);
  assert.equal(buttons[1].clicked, 1);
  assert.equal(state.focused, buttons[1]);
  assert.deepEqual(buttons.map((button) => button.tabIndex), [-1, 0]);
  assert.equal(key("d").defaultPrevented, undefined);
  assert.equal(buttons[0].clicked, 0);
});

test("letter shortcuts ignore inactive questions, dialogs, editing, modifiers and repeats", () => {
  const { buttons, key, state } = harness();
  state.enabled = false;
  key("a");
  state.enabled = true;
  state.active = false;
  key("a");
  state.active = true;
  state.dialog = true;
  key("a");
  state.dialog = false;
  key("a", { target: { closest: () => ({}) } });
  for (const property of ["ctrlKey", "altKey", "metaKey", "repeat", "isComposing", "defaultPrevented"]) {
    key("a", { [property]: true });
  }
  assert.equal(buttons[0].clicked, 0);
});

test("arrow keys move focus between choices without activating them", () => {
  const { buttons, handlers, state } = harness();
  const event = { key: "ArrowUp", target: buttons[0], preventDefault() { this.defaultPrevented = true; } };
  handlers.keydown(event);
  assert.equal(event.defaultPrevented, true);
  assert.equal(state.focused, buttons[3]);
  assert.deepEqual(buttons.map((button) => button.tabIndex), [-1, -1, -1, 0]);
  assert.equal(buttons[3].clicked, 0);
  handlers.focusin({ target: buttons[1] });
  assert.deepEqual(buttons.map((button) => button.tabIndex), [-1, 0, -1, -1]);
});
