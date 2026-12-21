# Sasyavardhana – Smart Farming Assistant for Grape Growers

A Flask web app that helps grape farmers:

- **Detect diseases** from photos of grape leaves and apples (deep learning)
- **Predict disease risk** from the local weather
- **Recommend a grape variety** from weather and soil data
- **Plan a vineyard**: farm layout, a 3-year task schedule, plant notes, alerts and a PDF plan
- **Work with consultants**, who can view assigned farms and leave comments
- **Shop** for pesticides, fertilisers and tools (cart and checkout)
- **Ask a chatbot** farming questions, by text or with a photo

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
│   │   ├── main.py         #   landing page, home page, error pages
│   │   ├── auth.py         #   farmer sign up / log in / log out
│   │   ├── farm.py         #   dashboard, farms, schedules, notes, alerts, PDF export
│   │   ├── consultant.py   #   consultant accounts and farm reviews
│   │   ├── disease.py      #   disease detection from photos
│   │   ├── weather.py      #   weather pages and weather-based disease prediction
│   │   ├── grape_variety.py#   grape variety recommendation
│   │   ├── chatbot.py      #   farming chatbot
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
│   │   ├── image_checks.py #   image preprocessing and leaf/apple checks
│   │   └── disease_info.py #   disease names, symptoms and treatments
│   ├── templates/          # HTML pages, grouped by feature
│   └── static/             # CSS, JavaScript and images
├── ml_models/              # Trained model files (.h5 / .pkl)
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
| `LANGFLOW_ID`, `LANGFLOW_FLOW_ID`, `LANGFLOW_TOKEN` | Text chatbot (DataStax Langflow) |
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
| `grape_disease_model.h5` | Grape leaf photo detection | ❌ missing |
| `apple_disease_model.h5` | Apple photo detection | ❌ missing |
| `grape_variety_model.pkl` | Grape variety recommendation | ❌ missing |

The app starts even when a model file is missing. Only the feature that needs it shows an error.

## Database

The app uses two MongoDB databases on the same cluster:

- `farm_planner`: users, consultants, farms, schedules, alerts, plant notes, comments
- `agrishield`: shop products, reviews and orders

On first start the app creates the indexes, adds the grape varieties, and loads demo products if the product list is empty.

## Known issues

- The Gemini model names used originally (`gemini-1.5-flash`, `gemini-pro`) may be retired. If AI answers stop working, set `GEMINI_MODEL` in `.env` to a current model. Until then the app shows built-in fallback advice.
- The weather page (`/weather1`) calls OpenWeather from the browser, so that API key is visible to visitors. Use a key with usage limits.
- Checkout does not take payments. It only clears the cart.
