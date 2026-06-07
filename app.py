from flask import Flask, request, jsonify, render_template
import concurrent.futures

app = Flask(__name__)

AGGREGATOR_SYSTEM = (
    "You have been given a user prompt and several candidate responses from "
    "other AI models. Synthesize a single, high-quality answer. Combine the "
    "strongest ideas, correct any errors, resolve contradictions, and do not "
    "simply copy any one response. Do not mention that you were given candidates."
)

def call_gemini(model, prompt, api_key, system=None, use_search=True):
    from google import genai
    from google.genai import types
    client = genai.Client(api_key=api_key)
    config_kwargs = {}
    if system:
        config_kwargs["system_instruction"] = system
    if use_search:
        config_kwargs["tools"] = [types.Tool(google_search=types.GoogleSearch())]
    config = types.GenerateContentConfig(**config_kwargs) if config_kwargs else None
    resp = client.models.generate_content(model=model, contents=prompt, config=config)
    return resp.text

def call_anthropic_model(model, prompt, api_key, system=None):
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    kwargs = {
        "model": model,
        "max_tokens": 1024,
        "messages": [{"role": "user", "content": prompt}]
    }
    if system:
        kwargs["system"] = system
    resp = client.messages.create(**kwargs)
    return "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/ask", methods=["POST"])
def ask():
    data = request.get_json()
    prompt = data.get("prompt", "").strip()
    gemini_key = data.get("gemini_key", "").strip()
    anthropic_key = data.get("anthropic_key", "").strip()

    if not prompt:
        return jsonify({"error": "No prompt provided"}), 400
    if not gemini_key:
        return jsonify({"error": "Gemini API key is required"}), 400

    # Build proposer list
    proposers = [
        ("Gemini 2.5 Flash",      lambda p=prompt, k=gemini_key: call_gemini("gemini-2.5-flash", p, k)),
        ("Gemini 2.5 Flash-Lite", lambda p=prompt, k=gemini_key: call_gemini("gemini-2.5-flash-lite", p, k)),
    ]
    if anthropic_key:
        proposers.append((
            "Claude Haiku",
            lambda p=prompt, k=anthropic_key: call_anthropic_model("claude-haiku-4-5-20251001", p, k)
        ))

    # Run proposers in parallel
    proposals, errors = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(proposers)) as pool:
        futures = {pool.submit(fn): name for name, fn in proposers}
        for fut in concurrent.futures.as_completed(futures):
            name = futures[fut]
            try:
                proposals.append({"model": name, "text": fut.result()})
            except Exception as e:
                errors.append({"model": name, "error": str(e)})

    if not proposals:
        return jsonify({"error": "All models failed", "details": errors}), 500

    # Single proposer — skip aggregation
    if len(proposals) == 1:
        return jsonify({
            "proposals": proposals,
            "final": proposals[0]["text"],
            "aggregator": proposals[0]["model"],
            "errors": errors
        })

    # Aggregate
    combined = "\n\n".join(
        f"--- Candidate {i+1} (from {p['model']}) ---\n{p['text']}"
        for i, p in enumerate(proposals)
    )
    agg_prompt = f"User prompt:\n{prompt}\n\n{combined}"
    try:
        final = call_gemini("gemini-2.5-flash", agg_prompt, gemini_key, system=AGGREGATOR_SYSTEM, use_search=False)
        aggregator = "Gemini 2.5 Flash"
    except Exception:
        final = proposals[0]["text"]
        aggregator = proposals[0]["model"] + " (fallback)"

    return jsonify({
        "proposals": proposals,
        "final": final,
        "aggregator": aggregator,
        "errors": errors
    })

if __name__ == "__main__":
    app.run(debug=True, port=5000)
