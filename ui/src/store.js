import { reactive } from "vue";
import {
  fetchMe,
  getToken,
  login as apiLogin,
  logout as apiLogout,
  register as apiRegister,
  setToken,
  clearToken,
} from "./api.js";

const state = reactive({
  user: null,
  loading: false,
});

export function useAuth() {
  async function loadSession() {
    if (!getToken()) return;
    try {
      state.user = await fetchMe();
    } catch {
      clearToken();
      state.user = null;
    }
  }

  async function register(payload) {
    const user = await apiRegister(payload);
    return user;
  }

  async function login(payload) {
    const data = await apiLogin(payload);
    setToken(data.token);
    state.user = { ...data, token: undefined };
    return state.user;
  }

  async function logout() {
    try {
      await apiLogout();
    } finally {
      clearToken();
      state.user = null;
    }
  }

  return { state, loadSession, register, login, logout };
}
