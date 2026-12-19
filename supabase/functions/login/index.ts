// Edge Function "login": sign in with a USERNAME and password.
// The email address is looked up here on the server and is never sent back.
import { createClient } from "npm:@supabase/supabase-js@2";

const url = Deno.env.get("SUPABASE_URL")!;
const env = (name: string) => {
  try { return JSON.parse(Deno.env.get(name) ?? "{}"); } catch { return {}; }
};
const publishableKeys: string[] = [
  ...(Object.values(env("SUPABASE_PUBLISHABLE_KEYS")) as string[]),
  Deno.env.get("SUPABASE_ANON_KEY") ?? "",
].filter(Boolean);
const secretKey: string =
  env("SUPABASE_SECRET_KEYS")["default"] ?? Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;

const reply = (body: unknown, status = 200) => Response.json(body, { status });
const WRONG = { code: "invalid_credentials", message: "Wrong email/username or password." };

Deno.serve(async (req) => {
  if (req.method !== "POST") return reply({ code: "method", message: "Use POST." }, 405);

  // Only our app (it sends the publishable key) may call this.
  if (!publishableKeys.includes(req.headers.get("apikey") ?? "")) {
    return reply({ code: "forbidden", message: "Not allowed." }, 403);
  }

  let body: { identifier?: string; password?: string };
  try { body = await req.json(); } catch { return reply(WRONG, 400); }
  const identifier = String(body.identifier ?? "").trim().toLowerCase();
  const password = String(body.password ?? "");
  if (!/^[a-z0-9_]{3,20}$/.test(identifier) || !password || password.length > 200) {
    return reply(WRONG, 401);
  }

  const admin = createClient(url, secretKey, { auth: { persistSession: false } });
  const anon = createClient(url, req.headers.get("apikey")!, { auth: { persistSession: false } });

  // An unknown username still goes through a sign-in attempt with a fake email,
  // so the answer and the timing look the same as a wrong password.
  let email = `nobody-${crypto.randomUUID()}@example.invalid`;
  const { data: profile } = await admin
    .from("profiles").select("user_id").eq("username", identifier).maybeSingle();
  if (profile) {
    const { data } = await admin.auth.admin.getUserById(profile.user_id);
    if (data?.user?.email) email = data.user.email;
  }

  const { data, error } = await anon.auth.signInWithPassword({ email, password });
  if (error || !data.session) {
    if (error?.code === "email_not_confirmed") {
      return reply({ code: "email_not_confirmed", message: "Please confirm your email first." }, 403);
    }
    return reply(WRONG, 401);
  }
  // Only the session goes back. No email, no user id.
  return reply({
    access_token: data.session.access_token,
    refresh_token: data.session.refresh_token,
    expires_in: data.session.expires_in,
  });
});
