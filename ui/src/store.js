import { reactive } from "vue";
import {
  confirmEmail as apiConfirmEmail,
  fetchMe,
  login as apiLogin,
  logout as apiLogout,
  register as apiRegister,
} from "./api.js";

const state = reactive({
  user: null,
  loading: false,
});

export function useAuth() {
  async function loadSession() {
    try {
      state.user = await fetchMe();
    } catch {
      state.user = null;
    }
  }

  async function register(payload) {
    const user = await apiRegister(payload);
    return user;
  }

  async function login(payload) {
    const user = await apiLogin(payload);
    state.user = user;
    return user;
  }

  async function logout() {
    try {
      await apiLogout();
    } finally {
      state.user = null;
    }
  }

  async function confirmEmail(token) {
    return apiConfirmEmail(token);
  }

  return { state, loadSession, register, login, logout, confirmEmail };
}
