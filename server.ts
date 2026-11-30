/**
 * MetroCare Healthcare Intelligence Hub - server for Google AI Studio / Cloud Run.
 *
 * - Serves the static app from ./public (index.html + the 18 MetroCare CSVs in public/data).
 * - Exposes POST /api/gemini, a thin stateless proxy to the Gemini API, so the
 *   GEMINI_API_KEY stays on the server and is never sent to the browser.
 *
 * The five MetroCare functions run in the BROWSER (the CSVs are loaded there and
 * never uploaded). The browser runs the function-calling loop:
 *   question -> /api/gemini -> model asks for a function -> browser runs MC.FN[name]
 *   -> functionResponse -> /api/gemini -> ... -> final JSON answer.
 * Only the question, function declarations and (trimmed) function results go to Gemini.
 */
import 'dotenv/config';
import express from 'express';
import compression from 'compression';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { GoogleGenAI } from '@google/genai';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT) || 3000;
const API_KEY = process.env.GEMINI_API_KEY || process.env.API_KEY || '';
// Change the model in the AI Studio Secrets panel (GEMINI_MODEL) or here.
const MODEL = process.env.GEMINI_MODEL || 'gemini-3.6-flash';

const ai = API_KEY ? new GoogleGenAI({ apiKey: API_KEY }) : null;
const app = express();
app.use(compression()); // the 18 bundled CSVs (~17 MB) compress to a few MB
app.use(express.json({ limit: '2mb' }));

app.get('/api/health', (_req, res) => {
  res.json({ gemini: Boolean(ai), model: MODEL });
});

app.post('/api/gemini', async (req, res) => {
  if (!ai) {
    res.status(503).json({ error: 'GEMINI_API_KEY is not set on the server.' });
    return;
  }
  const { contents, systemInstruction, functionDeclarations } = req.body || {};
  if (!Array.isArray(contents) || contents.length === 0 || contents.length > 40) {
    res.status(400).json({ error: 'contents must be a non-empty array (max 40 turns).' });
    return;
  }
  try {
    const response = await ai.models.generateContent({
      model: MODEL,
      contents,
      config: {
        systemInstruction: typeof systemInstruction === 'string' ? systemInstruction : undefined,
        tools: Array.isArray(functionDeclarations) ? [{ functionDeclarations }] : undefined,
        temperature: 0,
      },
    });
    const candidate = response.candidates?.[0];
    // Return the model turn unchanged (it may carry thoughtSignature parts that
    // must be sent back on the next turn of the function-calling loop).
    res.json({
      content: candidate?.content ?? { role: 'model', parts: [] },
      finishReason: candidate?.finishReason ?? null,
      model: MODEL,
    });
  } catch (err: any) {
    console.error('Gemini call failed:', err?.message || err);
    res.status(502).json({ error: err?.message || 'Gemini call failed.' });
  }
});

app.use(express.static(path.join(__dirname, 'public')));
app.get('/', (_req, res) => res.sendFile(path.join(__dirname, 'public', 'index.html')));

app.listen(PORT, '0.0.0.0', () => {
  console.log(`MetroCare Intelligence Hub on http://localhost:${PORT}  (Gemini: ${ai ? MODEL : 'no API key'})`);
});
