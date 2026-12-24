(() => {
  "use strict";

  let sequence = 0;
  const controls = new Set();
  document.addEventListener("pointerdown", event => {
    for (const root of controls) {
      if (!root.isConnected) { controls.delete(root); continue; }
      if (!root.contains(event.target)) root.close();
    }
  });
  const asOption = item => {
    if (Array.isArray(item)) return { value: String(item[0] ?? ""), label: String(item[1] ?? item[0] ?? "") };
    if (item && typeof item === "object") {
      return {
        value: String(item.value ?? ""),
        label: String(item.label ?? item.text ?? item.value ?? ""),
        disabled: !!item.disabled,
      };
    }
    return { value: String(item ?? ""), label: String(item ?? "") };
  };

  function enhance(root, { options, value } = {}) {
    if (!(root instanceof HTMLElement)) return null;
    if (root.dataset.ptgChoiceReady === "true") {
      controls.add(root);
      if (Array.isArray(options)) root.setOptions(options, value);
      return root;
    }
    root.dataset.ptgChoiceReady = "true";
    root.classList.add("ptg-choice-control");
    const id = root.id || `ptg-choice-${++sequence}`;
    root.id = id;
    const listId = `${id}-listbox`;
    const label = root.dataset.label || root.getAttribute("aria-label") || "گزینه‌ها";
    const trigger = document.createElement("button");
    trigger.type = "button";
    trigger.className = "ptg-choice-trigger";
    trigger.setAttribute("role", "combobox");
    trigger.setAttribute("aria-haspopup", "listbox");
    trigger.setAttribute("aria-expanded", "false");
    trigger.setAttribute("aria-controls", listId);
    trigger.setAttribute("aria-label", label);
    trigger.innerHTML = '<span class="ptg-choice-current"></span><svg class="ptg-choice-chevron" viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
    const currentLabel = trigger.querySelector(".ptg-choice-current");
    const panel = document.createElement("div");
    panel.className = "ptg-choice-panel";
    panel.id = listId;
    panel.setAttribute("role", "listbox");
    panel.setAttribute("aria-label", label);
    panel.hidden = true;
    root.replaceChildren(trigger, panel);

    let entries = [];
    let selectedValue = "";
    let disabled = false;
    const close = (returnFocus = false) => {
      if (panel.hidden) return;
      panel.hidden = true;
      trigger.setAttribute("aria-expanded", "false");
      if (returnFocus && !trigger.disabled) trigger.focus({ preventScroll: true });
    };
    const updateSelected = next => {
      selectedValue = String(next ?? "");
      const active = entries.find(entry => entry.value === selectedValue);
      currentLabel.textContent = active?.label || root.dataset.placeholder || "انتخاب کن";
      trigger.setAttribute("aria-valuetext", active?.label || "");
      entries.forEach(entry => {
        const selected = entry.value === selectedValue;
        entry.button.setAttribute("aria-selected", String(selected));
        entry.button.classList.toggle("is-selected", selected);
      });
    };
    const focusEntry = index => {
      const available = entries.filter(entry => !entry.disabled);
      if (!available.length) return;
      const clamped = Math.max(0, Math.min(available.length - 1, index));
      available[clamped].button.focus({ preventScroll: true });
      available[clamped].button.scrollIntoView({ block: "nearest" });
    };
    const open = (edge = "selected") => {
      if (disabled || trigger.disabled || !entries.some(entry => !entry.disabled)) return;
      panel.hidden = false;
      trigger.setAttribute("aria-expanded", "true");
      const available = entries.filter(entry => !entry.disabled);
      const selectedIndex = available.findIndex(entry => entry.value === selectedValue);
      focusEntry(edge === "first" ? 0 : edge === "last" ? available.length - 1
        : selectedIndex >= 0 ? selectedIndex : 0);
    };
    const emitChange = () => {
      root.dispatchEvent(new Event("input", { bubbles: true }));
      root.dispatchEvent(new Event("change", { bubbles: true }));
    };
    const choose = entry => {
      if (!entry || entry.disabled || disabled) return;
      const changed = selectedValue !== entry.value;
      updateSelected(entry.value);
      close(true);
      if (changed) emitChange();
    };
    const setOptions = (items, preferredValue) => {
      const previous = selectedValue;
      entries = (Array.isArray(items) ? items : []).map(asOption);
      panel.replaceChildren();
      entries.forEach((item, index) => {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "ptg-choice-option";
        button.id = `${listId}-option-${index + 1}`;
        button.tabIndex = -1;
        button.setAttribute("role", "option");
        button.setAttribute("aria-selected", "false");
        button.textContent = item.label;
        button.disabled = item.disabled;
        button.addEventListener("click", () => choose(entries[index]));
        button.addEventListener("keydown", event => {
          const available = entries.filter(entry => !entry.disabled);
          const currentIndex = available.indexOf(entries[index]);
          if (event.key === "ArrowDown" || event.key === "ArrowUp" || event.key === "Home" || event.key === "End") {
            event.preventDefault();
            event.stopPropagation();
            const target = event.key === "Home" ? 0 : event.key === "End" ? available.length - 1
              : currentIndex + (event.key === "ArrowDown" ? 1 : -1);
            focusEntry(target);
          } else if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            close(true);
          } else if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            event.stopPropagation();
            choose(entries[index]);
          } else if (event.key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
            const prefix = (root._ptgChoiceTypeahead || "") + event.key.toLocaleLowerCase();
            root._ptgChoiceTypeahead = prefix;
            clearTimeout(root._ptgChoiceTypeaheadTimer);
            root._ptgChoiceTypeaheadTimer = setTimeout(() => { root._ptgChoiceTypeahead = ""; }, 700);
            const match = available.findIndex(entry => entry.label.toLocaleLowerCase().startsWith(prefix));
            if (match >= 0) focusEntry(match);
          }
        });
        item.button = button;
        panel.append(button);
      });
      const requested = preferredValue === undefined ? previous : String(preferredValue ?? "");
      const fallback = root.dataset.value ?? root.dataset.defaultValue ?? "";
      const selected = entries.some(entry => entry.value === requested && !entry.disabled) ? requested
        : entries.some(entry => entry.value === fallback && !entry.disabled) ? fallback
          : entries.find(entry => !entry.disabled)?.value ?? "";
      updateSelected(selected);
    };

    trigger.addEventListener("click", () => panel.hidden ? open() : close());
    trigger.addEventListener("keydown", event => {
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        open(event.key === "ArrowUp" ? "last" : "selected");
      } else if (event.key === "Home" || event.key === "End") {
        event.preventDefault();
        open(event.key === "Home" ? "first" : "last");
      } else if (event.key === "Escape") {
        close();
      }
    });
    root.addEventListener("focusout", event => {
      if (!root.contains(event.relatedTarget)) close();
    });

    Object.defineProperties(root, {
      value: { configurable: true, get: () => selectedValue, set: updateSelected },
      disabled: {
        configurable: true,
        get: () => disabled,
        set: next => {
          disabled = !!next;
          trigger.disabled = disabled;
          root.setAttribute("aria-disabled", String(disabled));
          root.classList.toggle("is-disabled", disabled);
          if (disabled) close();
        },
      },
      options: { configurable: true, get: () => entries.map(({ value: itemValue, label: text, disabled: itemDisabled }) => ({ value: itemValue, text, label: text, disabled: itemDisabled })) },
      defaultValue: { configurable: true, get: () => root.dataset.defaultValue ?? root.dataset.value ?? "" },
    });
    root.setOptions = setOptions;
    root.open = open;
    root.close = close;
    const forwardLabelClick = labelElement => {
      labelElement.addEventListener("click", event => {
        if (root.contains(event.target) || trigger.disabled) return;
        event.preventDefault();
        trigger.focus({ preventScroll: true });
        open();
      });
    };
    document.querySelectorAll("label[for]").forEach(labelElement => {
      if (labelElement.htmlFor === id) forwardLabelClick(labelElement);
    });
    const wrappingLabel = root.closest("label");
    if (wrappingLabel) forwardLabelClick(wrappingLabel);
    const initialOptions = options || (() => {
      try { return JSON.parse(root.dataset.options || "[]"); } catch { return []; }
    })();
    setOptions(initialOptions, value === undefined ? root.dataset.value : value);
    root.disabled = root.hasAttribute("disabled") || root.dataset.disabled === "true";
    root.removeAttribute("disabled");
    const form = root.closest("form");
    if (form) form.addEventListener("reset", () => updateSelected(root.defaultValue));
    controls.add(root);
    return root;
  }

  function enhanceAll(root = document) {
    if (root?.matches?.("[data-ptg-choice]")) enhance(root);
    root?.querySelectorAll?.("[data-ptg-choice]").forEach(control => enhance(control));
  }

  function create(options, label, value = "") {
    const root = document.createElement("div");
    root.dataset.ptgChoice = "true";
    root.dataset.label = String(label || "گزینه‌ها");
    root.dataset.value = String(value ?? "");
    enhance(root, { options, value });
    return root;
  }

  window.PTGChoiceControl = Object.freeze({ enhance, enhanceAll, create });
})();
