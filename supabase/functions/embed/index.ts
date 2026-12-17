
import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import { withSupabase } from "npm:@supabase/server@1";

// Load the embedding model once per function instance.
const model = new Supabase.ai.Session("gte-small");

const MAX_BATCH_SIZE = 16;

export default {
  fetch: withSupabase(
    { auth: "secret" },
    async (req) => {
      if (req.method !== "POST") {
        return Response.json(
          { error: "Method not allowed." },
          { status: 405 }
        );
      }

      try {
        const body = await req.json();
        const texts = body.texts;

        if (
          !Array.isArray(texts) ||
          texts.length === 0 ||
          texts.length > MAX_BATCH_SIZE
        ) {
          return Response.json(
            { error: `Provide between 1 and ${MAX_BATCH_SIZE} texts.` },
            { status: 400 }
          );
        }

        if (
          texts.some(
            (text) =>
              typeof text !== "string" ||
              text.trim().length === 0
          )
        ) {
          return Response.json(
            { error: "Every text must be a non-empty string." },
            { status: 400 }
          );
        }

        const embeddings = await Promise.all(
          texts.map((text) =>
            model.run(text, {
              mean_pool: true,
              normalize: true
            })
          )
        );

        return Response.json({
          embeddings,
          dimensions: 384,
          model: "gte-small"
        });
      } catch (error) {
        console.error("Embedding generation failed:", error);

        return Response.json(
          { error: "Embedding generation failed." },
          { status: 500 }
        );
      }
    }
  )
};
