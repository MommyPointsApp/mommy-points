<script setup>
import { onMounted, reactive, ref } from "vue";
import { useAuth } from "./store.js";

const { state, loadSession, login, register, logout, confirmEmail } = useAuth();

const mode = reactive({ value: "login" });
const form = reactive({ email: "", displayName: "", password: "" });
const error = reactive({ value: "" });
const confirming = ref(false);
const confirmResult = ref("");

onMounted(async () => {
  await processConfirmationToken();
  await loadSession();
});

async function processConfirmationToken() {
  const params = new URLSearchParams(window.location.search);
  const token = params.get("token");
  if (!token) return;

  confirming.value = true;
  confirmResult.value = "";
  try {
    await confirmEmail(token);
    confirmResult.value = "Email confirmed. You can now log in.";
    mode.value = "login";
  } catch (e) {
    confirmResult.value = e.message || "Could not confirm email.";
  } finally {
    confirming.value = false;
    params.delete("token");
    const query = params.toString();
    const cleanUrl = window.location.pathname + (query ? `?${query}` : "");
    window.history.replaceState({}, "", cleanUrl);
  }
}

async function submit() {
  error.value = "";
  try {
    if (mode.value === "login") {
      await login({ email: form.email, password: form.password });
    } else {
      await register({
        email: form.email,
        displayName: form.displayName,
        password: form.password,
      });
      error.value = "Confirmation email sent. Check your inbox.";
    }
  } catch (e) {
    error.value = e.message;
  }
}

function switchMode(next) {
  mode.value = next;
  error.value = "";
}
</script>

<template>
  <main class="auth">
    <h1>Mommy Points</h1>

    <p v-if="confirming" class="pending">Confirming your email…</p>
    <p v-else-if="confirmResult" class="confirmed">{{ confirmResult }}</p>

    <section v-if="state.user" class="account">
      <p>Signed in as {{ state.user.displayName }}</p>
      <button @click="logout">Log out</button>
    </section>

    <form v-else @submit.prevent="submit" class="auth-form">
      <label>
        Email
        <input v-model="form.email" type="email" required />
      </label>

      <label v-if="mode.value === 'register'">
        Display name
        <input v-model="form.displayName" type="text" required />
      </label>

      <label>
        Password
        <input v-model="form.password" type="password" required />
      </label>

      <p v-if="error.value" class="error">{{ error.value }}</p>

      <button type="submit">
        {{ mode.value === "login" ? "Log in" : "Create account" }}
      </button>

      <p class="switch">
        <button type="button" @click="switchMode('register')" v-if="mode.value === 'login'">
          Create an account
        </button>
        <button type="button" @click="switchMode('login')" v-else>
          Back to login
        </button>
      </p>
    </form>
  </main>
</template>

<style>
body {
  font-family: system-ui, sans-serif;
  display: grid;
  place-items: center;
  min-height: 100vh;
  margin: 0;
}
.auth {
  width: 100%;
  max-width: 320px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.auth-form label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 0.9rem;
}
.error {
  color: #b00020;
  font-size: 0.85rem;
}
.pending {
  font-size: 0.85rem;
  opacity: 0.7;
}
.confirmed {
  color: #0a7d2c;
  font-size: 0.85rem;
}
.switch button {
  background: none;
  border: none;
  color: #0066cc;
  cursor: pointer;
}
</style>
