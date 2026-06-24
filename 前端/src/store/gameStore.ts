import { create } from "zustand";
import { api } from "../api/client";

export interface World {
  id: string;
  name: string;
  description: string;
  genre: string;
  central_conflict: string;
  initial_scene: string;
  rules: Record<string, unknown>;
  factions: unknown[];
  settings: Record<string, unknown>;
  status: "active" | "paused" | "archived";
  created_at: string;
}

export interface Character {
  id: string;
  world_id: string;
  name: string;
  age: number;
  gender: string;
  title: string;
  openness: number;
  conscientiousness: number;
  extraversion: number;
  agreeableness: number;
  neuroticism: number;
  role_archetype: string;
  core_values: string[];
  core_fears: string[];
  core_desires: string[];
  speech_style: string;
  backstory: string;
  goals: unknown[];
  secrets: unknown[];
  abilities: unknown[];
  status: string;
  location: string;
  faction_id: string;
  model_provider: string;
  avatar_url: string;
  created_at: string;
  updated_at: string;
}

export interface Event {
  id: string;
  world_id: string;
  tick: number;
  event_type: string;
  characters: string[];
  summary: string;
  content: string;
  location: string;
  importance: number;
  created_at: string;
}

export interface Chapter {
  id: string;
  world_id: string;
  index: number;
  title: string;
  content: string;
  start_tick: number;
  end_tick: number;
  summary: string;
  word_count: number;
  created_at: string;
}

export interface TickResult {
  world_id: string;
  ticks_executed: number;
  current_tick: number;
  events: Event[];
  chapter_id: string | null;
}

export interface GameState {
  // Data
  currentWorld: World | null;
  worlds: World[];
  characters: Character[];
  relationships: unknown[];
  events: Event[];
  chapters: Chapter[];

  // Control state
  isRunning: boolean;
  currentTick: number;
  tickSpeed: number;
  selectedCharacter: string | null;

  // Actions
  loadWorlds: () => Promise<void>;
  loadWorld: (id: string) => Promise<void>;
  loadCharacters: (worldId: string) => Promise<void>;
  loadEvents: (worldId: string) => Promise<void>;
  loadChapters: (worldId: string) => Promise<void>;
  createWorld: (name: string, description?: string, genre?: string, centralConflict?: string, initialScene?: string) => Promise<World>;
  deleteWorld: (id: string) => Promise<void>;
  createCharacter: (worldId: string, data: Partial<Character>) => Promise<Character>;
  updateCharacterInStore: (charId: string, partial: Partial<Character>) => void;
  loadArchetypes: () => Promise<any[]>;
  getArchetypePreset: (key: string) => Promise<any>;
  tick: () => Promise<void>;
  tickBatch: (n: number) => Promise<void>;
  setTickSpeed: (speed: number) => void;
  setRunning: (running: boolean) => void;
  selectCharacter: (id: string | null) => void;
  reset: (worldId: string) => Promise<void>;
  appendEvents: (newEvents: Event[]) => void;
}

export const useGameStore = create<GameState>((set, get) => ({
  // Initial state
  currentWorld: null,
  worlds: [],
  characters: [],
  relationships: [],
  events: [],
  chapters: [],
  isRunning: false,
  currentTick: 0,
  tickSpeed: 1000,
  selectedCharacter: null,

  // Actions
  loadWorlds: async () => {
    const worlds = await api.listWorlds();
    set({ worlds });
  },

  loadWorld: async (id: string) => {
    const world = await api.getWorld(id);
    set({ currentWorld: world, currentTick: 0 });
  },

  loadCharacters: async (worldId: string) => {
    const characters = await api.listCharacters(worldId);
    set({ characters });
  },

  loadEvents: async (worldId: string) => {
    const events = await api.getEvents(worldId, 500);
    set({ events: [...events].reverse() });
  },

  loadChapters: async (worldId: string) => {
    const chapters = await api.listChapters(worldId);
    set({ chapters });
  },

  createWorld: async (name: string, description = "", genre = "", centralConflict = "", initialScene = "") => {
    const world = await api.createWorld({
      name,
      description,
      genre,
      central_conflict: centralConflict,
      initial_scene: initialScene,
    });
    set((s) => ({ worlds: [...s.worlds, world] }));
    return world;
  },

  deleteWorld: async (id: string) => {
    await api.deleteWorld(id);
    set((s) => ({ worlds: s.worlds.filter((w) => w.id !== id) }));
  },

  updateCharacterInStore: (charId: string, partial: Partial<Character>) =>
    set((s) => ({
      characters: s.characters.map((c) =>
        c.id === charId ? { ...c, ...partial } : c
      ),
    })),

  createCharacter: async (worldId: string, data: Partial<Character>) => {
    const character = await api.createCharacter(worldId, data);
    set((s) => ({ characters: [...s.characters, character] }));
    return character;
  },

  loadArchetypes: async () => {
    return api.getArchetypes();
  },

  getArchetypePreset: async (key: string) => {
    return api.getArchetype(key);
  },

  tick: async () => {
    const { currentWorld } = get();
    if (!currentWorld) return;
    const result: TickResult = await api.tick(currentWorld.id);
    set({ currentTick: result.current_tick });
    // Reload events from API to refresh UI immediately
    const events = await api.getEvents(currentWorld.id, 500, 0);
    set({ events: [...events].reverse() });
  },

  tickBatch: async (n: number) => {
    const { currentWorld } = get();
    if (!currentWorld) return;
    const result: TickResult = await api.tickBatch(currentWorld.id, n);
    set({ currentTick: result.current_tick });
    // Reload events from API to refresh UI immediately
    const events = await api.getEvents(currentWorld.id, 500, 0);
    set({ events: [...events].reverse() });
  },

  setTickSpeed: (speed: number) => set({ tickSpeed: speed }),
  setRunning: (running: boolean) => set({ isRunning: running }),
  selectCharacter: (id: string | null) => set({ selectedCharacter: id }),

  reset: async (worldId: string) => {
    await api.resetWorld(worldId);
    set({ events: [], chapters: [], currentTick: 0 });
  },

  appendEvents: (newEvents: Event[]) =>
    set((s) => ({ events: [...newEvents, ...s.events] })),
}));
