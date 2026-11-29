import { useState } from "react";
import type { FormEvent } from "react";
import { ApiError } from "../api/client";
import { PostSignupLoginError, useAuth } from "../auth/auth-context";

type Mode = "login" | "register";

function describeError(error: unknown, mode: Mode): string {
  if (error instanceof PostSignupLoginError)
    return "Account created, but logging in failed. Switch to Log in and try again.";
  if (error instanceof ApiError) {
    if (error.status === 401) return "Wrong username or password.";
    if (error.status === 409)
      return "This username is already taken. Choose another.";
    if (error.status === 429) {
      const wait = error.retryAfter
        ? ` Try again in ${error.retryAfter} s.`
        : "";
      return `Too many failed login attempts.${wait}`;
    }
    if (error.status === 422)
      return "Check your username and password: they have an invalid length.";
    if (error.status === 0) return error.message;
  }
  return mode === "login"
    ? "Could not log in. Please try again."
    : "Could not sign up. Please try again.";
}

export function AuthForm() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<Mode>("login");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const isLogin = mode === "login";

  const switchMode = (next: Mode) => {
    setMode(next);
    setError(null);
  };

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = name.trim();
    // Same limits as the backend (SignUpRequest). Length is not checked on
    // login: older accounts may have been created under different rules.
    if (!isLogin) {
      if (trimmed.length < 3)
        return setError("Username must be at least 3 characters.");
      if (password.length < 6)
        return setError("Password must be at least 6 characters.");
    } else if (trimmed.length === 0 || password.length === 0) {
      return setError("Enter your username and password.");
    }

    setBusy(true);
    setError(null);
    try {
      if (isLogin) await login(trimmed, password);
      else await register(trimmed, password);
    } catch (err) {
      setError(describeError(err, mode));
      setBusy(false);
    }
    // On success the component unmounts, so setBusy is not needed.
  };

  return (
    <form className="auth-form" onSubmit={onSubmit} noValidate>
      <div className="mode-switch" role="group" aria-label="Mode">
        <button
          type="button"
          aria-pressed={isLogin}
          onClick={() => switchMode("login")}
        >
          Log in
        </button>
        <button
          type="button"
          aria-pressed={!isLogin}
          onClick={() => switchMode("register")}
        >
          Sign up
        </button>
      </div>

      <label>
        Username
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          autoComplete="username"
          autoCapitalize="none"
          spellCheck={false}
          maxLength={255}
        />
      </label>

      <label>
        Password
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete={isLogin ? "current-password" : "new-password"}
          maxLength={255}
        />
      </label>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}

      <button type="submit" className="primary" disabled={busy}>
        {busy ? "Please wait…" : isLogin ? "Sign in" : "Create account"}
      </button>
    </form>
  );
}
