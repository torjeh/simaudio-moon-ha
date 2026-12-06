// MOON by Simaudio card: a device's temperatures, volume controls (if it has them),
// plus any extra entities you pick.
//
//   type: custom:simaudio-moon-card
//   entity: media_player.moon_491        # any entity of the device (an amplifier has no media player)
//   title: Living room                   # optional, defaults to the device name
//   entities:                            # optional
//     - sensor.moon_461_main_temperature

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

class SimaudioMoonCard extends HTMLElement {
  static getConfigElement() {
    return document.createElement("simaudio-moon-card-editor");
  }

  static getStubConfig(hass) {
    // Prefer a media player (it has volume controls); otherwise any MOON entity, e.g. an amplifier's.
    const moon = Object.values(hass.entities).filter((e) => e.platform === "simaudio_moon");
    const pick = moon.find((e) => e.entity_id.startsWith("media_player.")) ?? moon[0];
    return { entity: pick?.entity_id ?? "" };
  }

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this.shadowRoot.addEventListener("click", (e) => this.onClick(e));
  }

  setConfig(config) {
    if (!config.entity) throw new Error("Choose a MOON device");
    this.config = config;
  }

  set hass(hass) {
    this._hass = hass;
    const main = hass.states[this.config.entity];
    const device = hass.entities[this.config.entity]?.device_id;
    const deviceName = hass.devices?.[device]?.name_by_user || hass.devices?.[device]?.name || main?.attributes.friendly_name;
    const temperatures = Object.values(hass.entities)
      .filter((e) => device && e.device_id === device)
      .map((e) => hass.states[e.entity_id])
      .filter((s) => s?.attributes.device_class === "temperature");
    const extras = (this.config.entities ?? []).map((id) => hass.states[id]).filter(Boolean);

    // Home Assistant calls this on every state change anywhere; only redraw when our data changed.
    const shown = JSON.stringify([this.config, main, temperatures, extras]);
    if (shown === this.shown) return;
    this.shown = shown;

    const body = main
      ? this.render(main, deviceName, temperatures, extras)
      : `<p>Entity not found: ${esc(this.config.entity)}</p>`;
    this.shadowRoot.innerHTML = `<style>${STYLE}</style><ha-card>${body}</ha-card>`;
  }

  render(main, device, temperatures, extras) {
    const player = main.entity_id.startsWith("media_player.") ? main : null;
    const off = player?.state === "off";
    const muted = player?.attributes.is_volume_muted;
    const disabled = off ? "disabled" : "";

    const row = (s) => {
      const name = s.attributes.friendly_name.replace(`${device} `, "");
      const { min, max, unit_of_measurement: unit = "" } = s.attributes;
      const outOfRange = max !== undefined && (Number(s.state) < min || Number(s.state) > max);
      const limit = max !== undefined ? `<small>max ${esc(max)}</small>` : "";
      return `
        <div class="row" data-entity="${esc(s.entity_id)}">
          <span>${esc(name)}</span>
          <span class="${outOfRange ? "bad" : ""}">${esc(s.state)} ${esc(unit)} ${limit}</span>
        </div>`;
    };

    return `
      <div class="header">
        ${esc(this.config.title || device)}
        <span class="state">${player ? (off ? "Standby" : esc(player.attributes.source ?? "On")) : ""}</span>
      </div>
      ${temperatures.map(row).join("")}
      ${player ? this.volume(player, off, muted, disabled) : ""}
      ${extras.map(row).join("")}`;
  }

  volume(player, off, muted, disabled) {
    return `
      <div class="volume">
        <button data-action="volume_down" ${disabled}>−</button>
        <span class="${muted ? "muted" : ""}">${esc(player.attributes.moon_volume ?? "–")}</span>
        <button data-action="volume_up" ${disabled}>+</button>
        <button data-action="mute" ${disabled}><ha-icon icon="mdi:volume-${muted ? "off" : "high"}"></ha-icon></button>
      </div>`;
  }

  onClick(e) {
    const el = e.composedPath().find((n) => n.dataset?.action || n.dataset?.entity);
    if (!el || el.disabled) return;
    const entity_id = this.config.entity;
    const action = el.dataset.action;
    if (action === "mute") {
      const muted = this._hass.states[entity_id].attributes.is_volume_muted;
      this._hass.callService("media_player", "volume_mute", { entity_id, is_volume_muted: !muted });
    } else if (action) {
      this._hass.callService("media_player", action, { entity_id });
    } else {
      // Clicking a row opens the entity's history/details.
      this.dispatchEvent(
        new CustomEvent("hass-more-info", { detail: { entityId: el.dataset.entity }, bubbles: true, composed: true })
      );
    }
  }

  getCardSize() {
    return 4;
  }
}

const STYLE = `
  ha-card { padding: 16px; }
  .header { display: flex; justify-content: space-between; font-size: 1.2em; margin-bottom: 8px; }
  .state { font-size: 0.8em; color: var(--secondary-text-color); }
  .row { display: flex; justify-content: space-between; padding: 4px 0; cursor: pointer; }
  small { color: var(--secondary-text-color); }
  .bad { color: var(--error-color); }
  .volume { display: flex; align-items: center; justify-content: center; gap: 16px; padding: 12px 0; }
  .volume span { font-size: 1.8em; min-width: 2.5em; text-align: center; }
  .muted { color: var(--disabled-text-color); text-decoration: line-through; }
  button { width: 40px; height: 40px; border-radius: 50%; border: none; font-size: 1.2em; cursor: pointer;
           color: var(--primary-text-color); background: var(--secondary-background-color); }
  button:disabled { opacity: 0.4; cursor: default; }
`;

// Visual editor: pick the device, and any extra entities to show on the card.
class SimaudioMoonCardEditor extends HTMLElement {
  setConfig(config) {
    this.config = config;
    this.update();
  }

  set hass(hass) {
    this._hass = hass;
    this.update();
  }

  update() {
    if (!this._hass || !this.config) return;
    if (!this.form) {
      this.form = document.createElement("ha-form");
      this.form.schema = [
        { name: "entity", required: true, selector: { entity: { filter: { integration: "simaudio_moon" } } } },
        { name: "title", selector: { text: {} } },
        { name: "entities", selector: { entity: { multiple: true, filter: { integration: "simaudio_moon" } } } },
      ];
      const labels = { entity: "MOON device", title: "Title (optional)", entities: "Extra entities to show" };
      this.form.computeLabel = (field) => labels[field.name];
      this.form.addEventListener("value-changed", (e) =>
        this.dispatchEvent(new CustomEvent("config-changed", { detail: { config: e.detail.value }, bubbles: true, composed: true }))
      );
      this.appendChild(this.form);
    }
    this.form.hass = this._hass;
    this.form.data = this.config;
  }
}

// Guarded, so the card also works if someone adds this file as a dashboard resource as well.
if (!customElements.get("simaudio-moon-card")) {
  customElements.define("simaudio-moon-card", SimaudioMoonCard);
  customElements.define("simaudio-moon-card-editor", SimaudioMoonCardEditor);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "simaudio-moon-card", name: "MOON by Simaudio", description: "Temperatures and volume." });
}
