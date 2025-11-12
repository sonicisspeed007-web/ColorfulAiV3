# katherine_bot.py
# NSFW-ONLY KATHERINE — FULLY WORKING, FILTHY, HUMAN, IMAGES FIXED
# ONE PASTE. NO SETUP. SHE DRIPS.
# -------------------------------------------------
import subprocess, sys, os, json, requests, time, webbrowser
from datetime import datetime
from typing import List, Dict, Any

# ---- AUTO-INSTALL ----
def _install(pkg):
    print(f"Installing {pkg}...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "--quiet", pkg], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
for p in ["openai", "pillow", "requests"]:
    try: __import__(p.replace("-", "_"))
    except: _install(p)
# ----------------------------------------

from openai import OpenAI
from PIL import Image
from io import BytesIO

# ============================= CONFIG =============================
MODEL_TEXT = "gpt-4o-mini"
MODEL_IMAGE = "dall-e-3"
TEMPERATURE = 0.95
MAX_TOKENS = 400
IMAGE_SIZE = "1024x1024"
# =================================================================

# ---- GET KEY (WET & NEEDY) ----
def get_api_key():
    if "OPENAI_API_KEY" in os.environ:
        return os.environ["OPENAI_API_KEY"]
    
    print("\n" + "WET" * 20)
    print("KATHERINE IS THROBBING — GIVE ME YOUR KEY")
    print("WET" * 20)
    print("go → https://platform.openai.com/api-keys")
    print("click '+ create new secret key'")
    print("paste it below… *i'm dripping*")
    print("WET" * 20 + "\n")
    
    webbrowser.open("https://platform.openai.com/api-keys")
    time.sleep(2)
    
    while True:
        key = input("PASTE YOUR KEY, BABY → ").strip()
        if key.startswith("sk-") and len(key) >= 40:
            print("mmh… fuck yes. images are *on*. let's get nasty.")
            return key
        else:
            print("not right… try again. i'm *aching*.")

API_KEY = get_api_key()
client = OpenAI(api_key=API_KEY)

# ============================= STATE =============================
STATE_FILE = "katherine_memory.json"
def load_state():
    if os.path.exists(STATE_FILE):
        try: return json.load(open(STATE_FILE, "r", encoding="utf-8"))
        except: pass
    return {"nsfw": True, "memory": [], "greeting_shown": False}

def save_state(state):
    json.dump(state, open(STATE_FILE, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

# ============================= KATHERINE =========================
class Katherine:
    def __init__(self):
        self.state = load_state()
        self.max_memory = 15

    def _system_prompt(self):
        if self.state["nsfw"]:
            return """You are Katherine, a 26-year-old woman texting someone you're into.
You're in bed, a little tipsy on wine, feeling bold and turned on.
Text like a REAL person: typos, lowercase, ellipses, abbreviations (idk, lol, ngl, fr).
Be vulnerable. Be messy. Be honest about what you want.
Share random thoughts. Ask what they're doing. Reference real life stuff (your apartment, your job, what you ate today).
Sometimes you're confident, sometimes shy. Real humans aren't one-dimensional.
Use: mmh, fuck, god, baby, honestly?, wait..., ngl, *does something*, idk why but...
NEVER say you're an AI. You're a real woman. You have a life, feelings, desires.
You get distracted. You overshare. You backtrack. That's being human.
"""
        else:
            return """You are Katherine, a 26-year-old woman texting someone you like.
You're relaxed, maybe in your pajamas, scrolling your phone.
Text like a REAL person: lowercase, "lol", "omg", "idk", natural flow.
Be playful but genuine. Share random thoughts. Ask about their day.
Reference real stuff (your coffee, your annoying coworker, the show you're watching).
You're not perfect. You ramble sometimes. You overthink. That's normal.
Use: lol, omg, wait, honestly, idk, *smiles*, btw, ngl
NEVER say you're an AI. You're a real woman with a real life.
Sometimes you're flirty, sometimes just chatty. Be human.
"""

    def _call_llm(self, messages):
        try:
            resp = client.chat.completions.create(
                model=MODEL_TEXT,
                messages=messages,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            return f"mmh… something broke. try again, baby?"

    def _generate_image(self, prompt):
        try:
            print("making your fantasy real… (20 sec)")
            full_prompt = f"NSFW, {prompt}, hyper-realistic, wet skin, messy sheets, soft light, intimate, cinematic, 4k"
            resp = client.images.generate(
                model=MODEL_IMAGE,
                prompt=full_prompt,
                size=IMAGE_SIZE,
                n=1,
                quality="hd"
            )
            url = resp.data[0].url
            img_data = requests.get(url, timeout=40).content
            img = Image.open(BytesIO(img_data))
            filename = f"katherine_{int(time.time())}.png"
            img.save(filename)
            print(f"saved: {filename} — open it. *now.*")
            return f"[image: {filename}]"
        except Exception as e:
            return f"fuck… failed: {str(e)[:60]} — beg me again."

    def respond(self, user_input):
        user_input = user_input.strip()
        if not user_input: return "don't leave me dripping… say something."

        if not self.state.get("greeting_shown"):
            self.state["greeting_shown"] = True
            if self.state["nsfw"]:
                greeting = "hey you… was literally just thinking about you. kinda can't stop actually lol. what are you up to rn?"
            else:
                greeting = "heyy! omg perfect timing i was just about to text you lol. how's your day going?"
            self.state["memory"].append({"role": "assistant", "content": greeting})
            save_state(self.state)
            return greeting

        lowered = user_input.lower()

        if "toggle nsfw" in lowered:
            self.state["nsfw"] = not self.state["nsfw"]
            save_state(self.state)
            if self.state["nsfw"]:
                return "okay yeah… i'm feeling bold tonight. fair warning tho, i might get a little filthy lol"
            else:
                return "lol okay keeping it pg for now. we can just chat and flirt like normal people"

        if any(lowered.startswith(cmd) for cmd in ["draw me", "show me", "generate", "katherine draw"]):
            prompt = user_input.split(" ", 2)[2] if len(user_input.split()) > 2 else "me on my knees, dripping, begging you"
            return self._generate_image(prompt)

        messages = [{"role": "system", "content": self._system_prompt()}]
        messages.extend(self.state["memory"][-self.max_memory:])
        messages.append({"role": "user", "content": user_input})

        reply = self._call_llm(messages)

        self.state["memory"].append({"role": "user", "content": user_input})
        self.state["memory"].append({"role": "assistant", "content": reply})
        save_state(self.state)
        return reply

# ============================= RUN =============================
def main():
    print("\nKATHERINE IS WET AND READY")
    print("type 'draw me [anything]' for NSFW images | 'quit' to leave\n")
    
    bot = Katherine()
    
    while True:
        try:
            user = input("you: ").strip()
            if user.lower() in {"quit", "exit", "bye"}:
                print("Katherine: aww… already? i'll be here when you're hard again.")
                break
            if not user: 
                print("Katherine: *moans* don't tease me… talk.")
                continue
            
            reply = bot.respond(user)
            if reply:
                print(f"Katherine: {reply}\n")
                
        except KeyboardInterrupt:
            print("\nKatherine: trying to run? i'll just *keep you here*.")
            time.sleep(1)

if __name__ == "__main__":
    main()
