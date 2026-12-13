// IMPACT-FIM Trial Finder: Claude for screening and extraction (Supabase Edge Function).
// The page sends a prompt; this function checks the caller is a team member who may write,
// calls Claude with the project's Anthropic API key (kept as a Supabase secret), and returns the text.
//
// Deploy:  supabase functions deploy claude
// Secret:  supabase secrets set ANTHROPIC_API_KEY=...
import Anthropic from "npm:@anthropic-ai/sdk";
import { createClient } from "npm:@supabase/supabase-js@2";

const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const reply = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

const anthropic = new Anthropic(); // reads ANTHROPIC_API_KEY

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return reply(405, { error: "POST only" });

  // Only signed-in team members who can write may spend API credit.
  const supabase = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_ANON_KEY")!, {
    global: { headers: { Authorization: req.headers.get("Authorization") ?? "" } },
  });
  const { data: role, error: roleErr } = await supabase.rpc("my_role");
  if (roleErr) return reply(401, { error: "Sign in first." });
  if (!["owner", "editor", "contributor"].includes(role)) return reply(403, { error: "Your role cannot use Claude." });

  let body: { prompt?: string; tier?: string };
  try { body = await req.json(); } catch { return reply(400, { error: "Bad JSON" }); }
  if (!body.prompt || typeof body.prompt !== "string") return reply(400, { error: "prompt is required" });

  // Screening is a short judgement; extraction reads whole papers and fills ~100 fields.
  const complex = body.tier === "complex";
  try {
    const msg = await anthropic.beta.messages.stream({
      model: "claude-opus-5-5",
      max_tokens: complex ? 64000 : 8000,
      output_config: { effort: complex ? "high" : "low" },
      betas: ["server-side-fallback-2026-07-01"],
      fallbacks: "default",
      messages: [{ role: "user", content: body.prompt }],
    }).finalMessage();
    if (msg.stop_reason === "refusal") return reply(422, { error: "Claude declined this request." });
    if (msg.stop_reason === "max_tokens") return reply(502, { error: "Claude's answer was cut off; try again." });
    const text = msg.content.filter((b) => b.type === "text").map((b) => (b as { text: string }).text).join("");
    return reply(200, { text, usage: msg.usage });
  } catch (e) {
    if (e instanceof Anthropic.RateLimitError) return reply(429, { error: "Claude is busy; try again in a minute." });
    if (e instanceof Anthropic.AuthenticationError) return reply(500, { error: "The Anthropic API key is missing or wrong." });
    if (e instanceof Anthropic.APIError) return reply(502, { error: `Claude API error ${e.status}` });
    return reply(500, { error: "Could not reach Claude." });
  }
});
