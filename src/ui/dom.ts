type Child = Node | string | null | false;
type Props = Record<string, string | number | boolean | null | ((e: never) => void)>;

/** Creates an element. `on*` props become listeners, booleans become attributes. */
export function h<K extends keyof HTMLElementTagNameMap>(tag: K, props: Props = {}, ...children: Child[]): HTMLElementTagNameMap[K] {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (typeof value === 'function') el.addEventListener(key.slice(2).toLowerCase(), value as unknown as EventListener);
    else if (value === true) el.setAttribute(key, '');
    else if (value !== false && value !== null) el.setAttribute(key, String(value));
  }
  for (const child of children) if (child !== null && child !== false) el.append(child);
  return el;
}

const PATHS = {
  arrow: '<path d="M12 3.5 20 11.5M12 3.5 4 11.5M12 3.5V21" />',
  map: '<path d="m3 6 6-2.5 6 2.5 6-2.5v14.5L15 20.5 9 18l-6 2.5zM9 3.5V18M15 6v14.5" />',
  settings: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9" /><circle cx="15" cy="7" r="2.2" /><circle cx="9" cy="17" r="2.2" />',
  help: '<path d="M8.6 9a3.5 3.5 0 1 1 5.2 3c-1.2.7-1.8 1.3-1.8 2.6" /><path d="M12 18.4v.2" />',
  morning: '<circle cx="12" cy="12" r="4" /><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4" />',
  golden: '<path d="M7 16a5 5 0 0 1 10 0M2.5 16h19M6 20h12M12 5v3M4.5 9.5 6.4 11M19.5 9.5 17.6 11" />',
  night: '<path d="M19.5 14.4A8 8 0 0 1 9.6 4.5a8 8 0 1 0 9.9 9.9z" />',
  close: '<path d="m6 6 12 12M18 6 6 18" />',
  previous: '<path d="M14.5 5.5 8 12l6.5 6.5" />',
  next: '<path d="M9.5 5.5 16 12l-6.5 6.5" />',
  pause: '<path d="M9 5.5v13M15 5.5v13" />',
  play: '<path d="M8 5.5v13l10-6.5z" />',
  run: '<circle cx="14.6" cy="4.6" r="1.7" /><path d="m6 9.5 3.6-2 3.8 1.3-2 5 3.6 2.4-.8 4.8M11.4 13.8 9.6 17l-4.6.4M13.4 8.8l2 2.7 3.6-.3" />',
  wave: '<path d="M8 12.5V6.2a1.4 1.4 0 0 1 2.8 0V11M10.8 10.6V4.6a1.4 1.4 0 0 1 2.8 0v6M13.6 10.8V6a1.4 1.4 0 0 1 2.8 0v8.2a6.3 6.3 0 0 1-11.6 3.4l-2-3.4a1.4 1.4 0 0 1 2.4-1.5L8 15M19 4.2a6 6 0 0 1 1.8 3.4" />',
  full: '<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" />',
  small: '<path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5" />',
  external: '<path d="M13.5 4.5h6v6M19.5 4.5 11 13M17 14v5.5H4.5V7H10" />',
  quiet: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 10a3 3 0 0 1 0 4" />',
  loud: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 10a3 3 0 0 1 0 4M18 7a7 7 0 0 1 0 10" />',
  muted: '<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.5l5 5M21 9.5l-5 5" />',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5" />',
} as const;
export type IconName = keyof typeof PATHS;

export function icon(name: IconName): SVGSVGElement {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', 'icon');
  svg.setAttribute('aria-hidden', 'true');
  svg.innerHTML = PATHS[name];
  return svg;
}

export function iconButton(name: IconName, label: string, onClick: () => void, key?: string): HTMLButtonElement {
  return h(
    'button',
    { type: 'button', class: 'icon-button', 'aria-label': label, title: key ? `${label} (${key})` : label, onClick },
    icon(name),
  );
}

export interface RadioOption<T extends string> {
  value: T;
  label: string;
}

/** A labelled row of native radio buttons, so arrow keys and screen readers work without extra code. */
export function radioGroup<T extends string>(
  name: string,
  legend: string,
  options: RadioOption<T>[],
  onChange: (value: T) => void,
): { element: HTMLFieldSetElement; set: (value: T) => void } {
  const inputs = new Map<T, HTMLInputElement>();
  const element = h(
    'fieldset',
    { class: 'choice' },
    h('legend', {}, legend),
    h(
      'div',
      { class: 'choice-row' },
      ...options.map(({ value, label }) => {
        const input = h('input', { type: 'radio', name, value, onChange: () => onChange(value) });
        inputs.set(value, input);
        return h('label', {}, input, h('span', {}, label));
      }),
    ),
  );
  return {
    element,
    set: (value) => {
      const input = inputs.get(value);
      if (input) input.checked = true;
    },
  };
}
