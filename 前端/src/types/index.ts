/** Shared TypeScript interfaces for the Stellar Narrative Arc frontend. */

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
  cause_id?: string;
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

export interface Relationship {
  id: string;
  world_id: string;
  character_a: string;
  character_b: string;
  affinity: number;
  trust: number;
  awe: number;
  relationship_type: string;
  updated_at: string;
}

export interface Archetype {
  value: string;
  label: string;
  desc: string;
}

export interface ArchetypePreset {
  openness: number;
  conscientiousness: number;
  extraversion: number;
  agreeableness: number;
  neuroticism: number;
  core_values: string[];
  core_fears: string[];
  core_desires: string[];
  speech_style: string;
  role_archetype: string;
  title_hint: string;
}

export interface TickResult {
  world_id: string;
  ticks_executed: number;
  current_tick: number;
  events: Event[];
  chapter_id: string | null;
}

// ── Request types ──

export interface CreateWorldRequest {
  name: string;
  description?: string;
  genre?: string;
  central_conflict?: string;
  initial_scene?: string;
}

export interface UpdateWorldRequest {
  name?: string;
  description?: string;
  genre?: string;
  central_conflict?: string;
  initial_scene?: string;
  status?: "active" | "paused" | "archived";
}

export interface CreateCharacterRequest {
  name?: string;
  age?: number;
  gender?: string;
  title?: string;
  openness?: number;
  conscientiousness?: number;
  extraversion?: number;
  agreeableness?: number;
  neuroticism?: number;
  role_archetype?: string;
  core_values?: string[];
  core_fears?: string[];
  core_desires?: string[];
  speech_style?: string;
  backstory?: string;
  goals?: unknown[];
  secrets?: unknown[];
  abilities?: unknown[];
  status?: string;
  location?: string;
  faction_id?: string;
  model_provider?: string;
  avatar_url?: string;
}

export interface UpdateCharacterRequest {
  name?: string;
  age?: number;
  gender?: string;
  title?: string;
  openness?: number;
  conscientiousness?: number;
  extraversion?: number;
  agreeableness?: number;
  neuroticism?: number;
  role_archetype?: string;
  core_values?: string[];
  core_fears?: string[];
  core_desires?: string[];
  speech_style?: string;
  backstory?: string;
  goals?: unknown[];
  secrets?: unknown[];
  abilities?: unknown[];
  status?: string;
  location?: string;
  faction_id?: string;
  model_provider?: string;
  avatar_url?: string;
}

export interface TickBatchRequest {
  world_id: string;
  batch_size: number;
}

export interface GenerateChapterRequest {
  batch_size: number;
}

export interface GenerateChapterResponse {
  chapter_id: string | null;
}
