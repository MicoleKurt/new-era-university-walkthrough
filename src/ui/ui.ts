import type { CampusData, CharacterId, Ground, QualityChoice, Stop, TimeOfDay } from '../types';
import { tourMinutes } from '../tour/tour';
import { Curtain } from './curtain';
import { FilmDialog, HelpDialog, MapDialog, SettingsDialog } from './dialogs';
import { Hud, type HudActions } from './hud';
import { type MapState, MapView } from './map-view';
import { DISCLAIMER, StartScreen } from './screens';
import { StopPanel } from './stop-panel';

const MINIMAP_RADIUS = 62;

export interface UiActions extends Pick<HudActions, 'onTime' | 'onPrompt' | 'onRunToggle' | 'onWave' | 'onMute'> {
  mapState: () => MapState;
  onCharacter: (id: CharacterId) => void;
  onWalk: () => void;
  onTour: () => void;
  onTravel: (stop: Stop) => void;
  onPanelClose: () => void;
  onPrevious: () => void;
  onNext: () => void;
  onPause: () => void;
  onStills: () => void;
  onSetTime: (time: TimeOfDay) => void;
  onGround: (ground: Ground) => void;
  onQuality: (quality: QualityChoice) => void;
  onSound: (on: boolean) => void;
  onVolume: (volume: number) => void;
  onMusic: (on: boolean) => void;
  onMusicVolume: (volume: number) => void;
  onSpeed: (on: boolean) => void;
  onAlwaysRun: (on: boolean) => void;
  onPointerLock: (on: boolean) => void;
  onChangeCharacter: () => void;
  onOpenSettings: () => void;
  /** A dialog opened or closed. */
  onDialog: () => void;
}

/** Builds every part of the interface and puts it on the page. */
export class Ui {
  readonly start: StartScreen;
  readonly hud: Hud;
  readonly panel: StopPanel;
  readonly map: MapDialog;
  readonly settings: SettingsDialog;
  readonly help: HelpDialog;
  readonly film: FilmDialog | null;
  readonly curtain = new Curtain();
  readonly minimap: MapView;
  private readonly announcer = document.getElementById('announcer');

  constructor(root: HTMLElement, data: CampusData, base: string, joystick: HTMLElement, actions: UiActions) {
    this.film = data.film ? new FilmDialog(base + data.film, actions.onDialog) : null;
    this.start = new StartScreen(data.stops.length, tourMinutes(data.stops), this.film !== null, { ...actions, onFilm: () => this.film?.open() });
    this.minimap = new MapView(data.map, data.stops, MINIMAP_RADIUS);
    this.map = new MapDialog(data, actions.mapState, actions, actions.onDialog);
    this.settings = new SettingsDialog({ ...actions, onTime: actions.onSetTime }, actions.onDialog);
    this.help = new HelpDialog(DISCLAIMER, actions.onDialog);
    this.panel = new StopPanel({ ...actions, onClose: actions.onPanelClose });
    this.hud = new Hud(this.minimap, joystick, {
      ...actions,
      onMap: () => this.map.open(),
      onSettings: actions.onOpenSettings,
      onHelp: () => this.help.open(),
      onMinimapClick: (x, y) => {
        const stop = this.minimap.stopAt(x, y);
        if (stop) actions.onTravel(stop);
        else this.map.open();
      },
    });
    root.append(
      this.hud.element,
      this.panel.element,
      this.curtain.element,
      this.start.element,
      this.map.element,
      this.settings.element,
      this.help.element,
    );
    if (this.film) root.append(this.film.element);
  }

  announce(message: string): void {
    if (this.announcer) this.announcer.textContent = message;
  }
}
