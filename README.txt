CHORUS — Multi-AI Synthesis Web App
=====================================

RUNNING LOCALLY
---------------
1. Install dependencies:
   py -m pip install flask google-genai anthropic

2. Start the server:
   py app.py

3. Open your browser to:
   http://localhost:5000

4. Click "API Keys" in the top-right, enter your Gemini key, save, and go!


SHARING WITH ANYONE ON THE INTERNET (Render — free)
-----------------------------------------------------
1. Create a free account at https://render.com

2. Create a new GitHub repo and upload these files:
   - app.py
   - requirements.txt
   - templates/index.html

3. On Render, click "New Web Service", connect your GitHub repo, and set:
   - Build Command:  pip install -r requirements.txt
   - Start Command:  python app.py

4. Deploy. Render gives you a public URL like https://chorus-xxxx.onrender.com

5. Share that URL with anyone. They bring their own Gemini key —
   no cost to you per visitor.


NOTES
-----
- API keys entered by visitors are used only for that request and never stored.
- The free Render tier spins down after inactivity; first load may take ~30 seconds.
- For always-on hosting, upgrade to Render's paid tier or use Railway/Fly.io.
