import axios from "axios";

import type { QueryRequestBody } from "../types";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || "/api",
  timeout: 30000,
});

export const fetchAgents = async (): Promise<string[]> => {
  const { data } = await api.get<string[]>("/agents");
  return data;
};

export const fetchConfig = async () => {
  const { data } = await api.get("/config");
  return data;
};

export const runQuery = async (payload: QueryRequestBody) => {
  const { data } = await api.post("/query", payload);
  return data;
};

