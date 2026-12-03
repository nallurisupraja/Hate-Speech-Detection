# Hate Speech Detection — Speech-to-Text Screening System

A production-style Flask application that transcribes spoken audio to
text and screens it with a trained hate-speech classifier, logging
every check as a numbered case with a full confidence breakdown.
Includes user registration/login, a live analytics dashboard, and a
searchable case history.

## Stack

- **Backend:** Flask, Flask-Login, Flask-Bcrypt, Flask-WTF
- **Database:** SQLite via SQLAlchemy (`instance/hate_speech_detection.db`, created automatically)
- **ML:** scikit-learn (TF-IDF + Logistic Regression / Linear SVM / Naive
  Bayes / Random Forest, best model auto-selected on a held-out split)
- **Speech-to-text:** live in-browser transcription via the Web Speech
  API, with a SpeechRecognition (Google Web Speech API) + pydub
  server-side fallback for uploaded audio files and unsupported browsers
- **Charts:** Chart.js (dashboard trend + verdict breakdown), plus a
  custom SVG radial confidence gauge on each case

## 1. Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Audio file transcription needs **ffmpeg** on your system PATH (used by
pydub to convert uploaded audio to WAV before recognition):

- macOS: `brew install ffmpeg`
- Ubuntu/Debian: `sudo apt install ffmpeg`
- Windows: download from ffmpeg.org and add the `bin` folder to PATH

Live mic screening (Chrome/Edge) runs entirely in the browser via the
Web Speech API and needs no server-side audio processing. Uploading a
pre-recorded file, or using a browser without Web Speech support, calls
Google's public speech API from the server at request time — that path
needs outbound internet access on the machine running the app. Typing
or pasting a transcript directly never needs internet.

## 2. Generate the dataset and train the model

Trained model files are already included in `ml/`, but to regenerate
them from scratch:

```bash
python ml/generate_dataset.py   # writes ml/dataset.csv (~1,250 rows)
python ml/train_model.py        # writes ml/best_model.pkl, vectorizer.pkl, metrics.json
```

`train_model.py` trains four candidate models (Logistic Regression,
Linear SVM, Multinomial Naive Bayes, Random Forest) and automatically
keeps whichever scores highest on macro-F1.

## 3. (Optional) seed a demo account

```bash
python seed.py
```

Creates `demo@hatespeechdetect.app` / `DemoPass123` with a few sample
cases already logged, so the dashboard and charts have data immediately.

## 4. Run the app

```bash
python app.py
```

Visit `http://localhost:5000`. Register a reviewer account (you'll be
issued a reviewer ID), sign in, and open **New Screening** to paste a
transcript, upload an audio file, or click the microphone button to
transcribe live as you speak.

## Project layout

```
app.py                 application factory + entry point
config.py               settings (secret key, DB URI, upload limits)
extensions.py            shared Flask extension instances
models.py                User and Case SQLAlchemy models
forms.py                 WTForms for register/login/screening
auth.py                  auth blueprint (register, login, logout)
main.py                  main blueprint (dashboard, screening, history, charts)
utils/transcribe.py      audio -> text via SpeechRecognition + pydub (fallback path)
utils/classifier.py      loads the trained model, predicts label + full distribution
ml/generate_dataset.py   synthetic dataset generator
ml/train_model.py        multi-model training + selection
templates/               Jinja2 templates (sidebar dashboard UI)
static/css/style.css     full stylesheet
seed.py                  optional demo data
```

## Notes

- The training dataset is synthetic and template-generated (no slurs,
  no real individuals) — good for demonstrating the full pipeline, but
  swap in a real labeled corpus before using this for anything beyond a
  demo.
- `SECRET_KEY` in `config.py` should be overridden via the `SECRET_KEY`
  environment variable in any real deployment, and `debug=True` in
  `app.py` should be turned off in production.
- This tool produces an automated screening signal, not a legal or
  moderation determination.
