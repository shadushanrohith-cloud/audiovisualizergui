# VOXY

Setup: copy `.env.example` to `.env` and fill in the values (your Supabase URL and publishable key). Then run `python src/main.py`.

Supabase setup (once per project): run `supabase/setup.sql` in the SQL Editor and deploy `supabase/functions/login/index.ts` as an Edge Function named `login` with "Verify JWT" turned off.
