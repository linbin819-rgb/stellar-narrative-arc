/** Fetch wrapper around the Stellar Narrative Arc backend API. */

import type {
  World,
  Character,
  Event,
  Chapter,
  Archetype,
  ArchetypePreset,
  TickResult,
  CreateWorldRequest,
  UpdateWorldRequest,
  CreateCharacterRequest,
  UpdateCharacterRequest,
  GenerateChapterRequest,
  GenerateChapterResponse,
} from "../types";

const BASE_URL = "/api/v1";

async function request<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });
  if (!res.ok) {
    const text = await res.text();
    let msg = `HTTP ${res.status}`;
    try {
      const detail = JSON.parse(text);
      if (typeof detail.detail === "string") msg = detail.detail;
      else if (Array.isArray(detail.detail))
        msg = detail.detail.map((d: { msg: string }) => d.msg).join("; ");
    } catch {
      /* ignore parse errors */
    }
    throw new Error(msg);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  // Worlds
  listWorlds: () => request<World[]>("/worlds"),
  getWorld: (id: string) => request<World>(`/worlds/${id}`),
  createWorld: (data: CreateWorldRequest) =>
    request<World>("/worlds", { method: "POST", body: JSON.stringify(data) }),
  updateWorld: (id: string, data: UpdateWorldRequest) =>
    request<World>(`/worlds/${id}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteWorld: (id: string) =>
    request<void>(`/worlds/${id}`, { method: "DELETE" }),

  // Characters
  listCharacters: (worldId: string) =>
    request<Character[]>(`/worlds/${worldId}/characters`),
  getCharacter: (worldId: string, charId: string) =>
    request<Character>(`/worlds/${worldId}/characters/${charId}`),
  createCharacter: (worldId: string, data: CreateCharacterRequest) =>
    request<Character>(`/worlds/${worldId}/characters`, {
      method: "POST",
      body: JSON.stringify(data),
    }),
  updateCharacter: (
    worldId: string,
    charId: string,
    data: UpdateCharacterRequest,
  ) =>
    request<Character>(`/worlds/${worldId}/characters/${charId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    }),
  deleteCharacter: (worldId: string, charId: string) =>
    request<void>(`/worlds/${worldId}/characters/${charId}`, {
      method: "DELETE",
    }),

  // Narrative
  tick: (worldId: string) =>
    request<TickResult>(`/worlds/${worldId}/tick`, { method: "POST" }),
  tickBatch: (worldId: string, batchSize: number) =>
    request<TickResult>(`/worlds/${worldId}/tick/batch`, {
      method: "POST",
      body: JSON.stringify({ world_id: worldId, batch_size: batchSize }),
    }),
  generateChapter: (
    worldId: string,
    data: GenerateChapterRequest,
    signal?: AbortSignal,
  ) =>
    request<GenerateChapterResponse>(`/worlds/${worldId}/generate-chapter`, {
      method: "POST",
      body: JSON.stringify(data),
      signal,
    }),
  getEvents: (worldId: string, limit = 500, offset = 0) =>
    request<Event[]>(
      `/worlds/${worldId}/events?limit=${limit}&offset=${offset}`,
    ),
  listChapters: (worldId: string) =>
    request<Chapter[]>(`/worlds/${worldId}/chapters`),
  getChapter: (worldId: string, chapterId: string) =>
    request<Chapter>(`/worlds/${worldId}/chapters/${chapterId}`),
  resetWorld: (worldId: string) =>
    request<void>(`/worlds/${worldId}/reset`, { method: "POST" }),

  // Archetypes
  getArchetypes: () => request<Archetype[]>("/settings/archetypes"),
  getArchetype: (key: string) =>
    request<ArchetypePreset>(`/settings/archetypes/${key}`),

  // Health
  health: () => request<Record<string, unknown>>("/health"),
};
