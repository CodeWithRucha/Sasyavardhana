# Sasyavardhana – Smart Farming Assistant for Grape Growers

A Flask web app that helps grape farmers:

- **Detect diseases** from photos of grape leaves (deep learning)
- **Predict disease risk** from the local weather
- **Recommend a grape variety** from weather and soil data
- **Plan a vineyard**: farm layout, a 3-year task schedule, plant notes, alerts and a PDF plan
- **Work with consultants**, who can view assigned farms and leave comments
- **Shop** for pesticides, fertilisers and tools (cart and checkout)
- **Ask an AI farm assistant** (Google Gemini) by text, voice or photo, in English and Indian languages

## Project structure

```text
Sasyavardhana/
├── run.py                  # Start the app: python run.py
├── requirements.txt        # Python packages
├── .env.example            # Template for your .env file (settings and API keys)
├── app/
│   ├── __init__.py         # create_app(): builds the Flask app
│   ├── config.py           # All settings, read from .env
│   ├── routes/             # Pages and API endpoints, one file per feature
│   │   ├── main.py         #   home page, error pages
│   │   ├── auth.py         #   farmer sign up / log in / log out
│   │   ├── farm.py         #   dashboard, farms, schedules, notes, alerts, PDF export
│   │   ├── consultant.py   #   consultant accounts and farm reviews
│   │   ├── disease.py      #   grape leaf disease detection
│   │   ├── weather.py      #   weather pages and weather-based disease prediction
│   │   ├── grape_variety.py#   grape variety recommendation
│   │   ├── chatbot.py      #   AI farm assistant (Gemini)
│   │   └── shop.py         #   products, reviews, cart, checkout
│   ├── services/           # Logic used by the routes
│   │   ├── weather.py      #   OpenWeather API
│   │   ├── gemini.py       #   Google Gemini API
│   │   ├── farm_planning.py#   timeline, layout, seasonal activities
│   │   └── pdf_report.py   #   PDF farm plan
│   ├── db/                 # MongoDB access
│   │   ├── __init__.py     #   shared connection
│   │   ├── farm_planner.py #   users, farms, consultants, schedules, alerts, notes, comments
│   │   ├── shop.py         #   products, reviews, orders
│   │   └── sample_data.py  #   demo products loaded on first run
│   ├── ml/                 # Machine learning helpers
│   │   ├── loader.py       #   loads the model files (only when first needed)
│   │   ├── image_checks.py #   image preprocessing and leaf checks
│   │   └── disease_info.py #   disease names, symptoms and treatments
│   ├── templates/          # HTML pages, grouped by feature
│   │   ├── base.html       #   shared layout: header, footer, styles (every page extends it)
│   │   └── partials/       #   header, footer and page-header pieces
│   └── static/             # CSS, JavaScript and images
│       └── css/main.css    #   shared design: colours, buttons, cards, header, footer
├── ml_models/              # Trained model files (.h5 / .pkl)
├── scripts/                # train_grape_disease_model.py (retrain the leaf model)
└── instance/               # Files created while running (uploads, PDFs) – not in git
```

## Setup

You need **Python 3.10–3.12** (TensorFlow does not support newer versions yet).

1. Create and activate a virtual environment

   macOS / Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
   Windows:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

2. Install the packages
   ```bash
   pip install -r requirements.txt
   ```

3. Create your settings file
   ```bash
   cp .env.example .env
   ```
   Then open `.env` and fill in your MongoDB connection string and API keys (see the table below).

4. Start the app
   ```bash
   python run.py
   ```
   Open **http://127.0.0.1:5001** in your browser.

## Settings (.env)

| Setting | What it is for |
|---|---|
| `SECRET_KEY` | Keeps users logged in securely. Any long random text. |
| `MONGO_URI` | MongoDB Atlas connection string |
| `OPENWEATHER_API_KEY` | Weather data ([openweathermap.org](https://openweathermap.org/api)) |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | AI advice and photo questions in the chatbot ([Google AI Studio](https://aistudio.google.com/app/apikey)) |
| `FLASK_DEBUG` | `1` shows detailed errors while developing. Use `0` in production. |
| `PORT` | Port the app runs on (default 5001) |

`.env` is listed in `.gitignore`. **Never commit it.**

## ML models

Put the trained model files in `ml_models/`:

| File | Used by | In repo? |
|---|---|---|
| `weather_disease_model.h5` | Weather-based disease prediction | ✅ |
| `weather_scaler.pkl` | Scales the weather inputs for the model above | ✅ |
| `weather_label_encoder.pkl` | Label encoder saved with the weather model (not used by the code) | ✅ |
| `grape_disease_model.h5` | Grape leaf photo detection (Black Rot, Leaf Blight, ESCA, Healthy; 98% on held-out photos) | ✅ |
| `grape_variety_model.pkl` | Grape variety recommendation (needs scikit-learn 1.6.1) | ❌ too big for GitHub (289 MB) – share it separately, e.g. Google Drive |

The app starts even when a model file is missing. Only the feature that needs it shows an error.

### Retrain the leaf disease model

1. Download the grape folders (`Grape___*`) from the [PlantVillage dataset](https://github.com/spMohanty/PlantVillage-Dataset) (`raw/color`).
2. Run `python scripts/train_grape_disease_model.py --data /path/to/raw/color`
3. It saves `ml_models/grape_disease_model.h5` (MobileNetV2, 10 to 20 minutes on a laptop) and prints the accuracy.

## Database

The app uses two MongoDB databases on the same cluster:

- `farm_planner`: users, consultants, farms, schedules, alerts, plant notes, comments
- `agrishield`: shop products, reviews and orders

On first start the app creates the indexes, adds the grape varieties, and loads demo products if the product list is empty.

## Known issues

- The default Gemini model is `gemini-2.5-flash`. If Google retires it, set `GEMINI_MODEL` in `.env` to a current model.
- The leaf model was trained on PlantVillage photos (single leaf, plain background). Field photos with busy backgrounds can be less accurate.
- The weather page (`/weather1`) calls OpenWeather from the browser, so that API key is visible to visitors. Use a key with usage limits.
- Checkout does not take payments. It only clears the cart.
