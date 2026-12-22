/* Disease risk forecast page (templates/weather/disease_forecast.html).
   Talks to POST /get_weather and POST /predict_disease. */
document.addEventListener('DOMContentLoaded', function () {
    'use strict';

    // DOM elements
    const geolocateBtn = document.getElementById('geolocate-btn');
    const coordinatesDiv = document.getElementById('coordinates');
    const latLonSpan = document.getElementById('lat-lon');
    const useCoordinatesBtn = document.getElementById('use-coordinates');
    const cityInput = document.getElementById('city-input');
    const searchCityBtn = document.getElementById('search-city-btn');
    const weatherSection = document.getElementById('weather-section');
    const predictionSection = document.getElementById('prediction-section');
    const predictDiseaseBtn = document.getElementById('predict-disease-btn');
    const newPredictionBtn = document.getElementById('new-prediction-btn');
    const loadingOverlay = document.getElementById('loading-overlay');
    const loadingText = document.getElementById('loading-text');
    const errorModal = document.getElementById('error-modal');
    const errorMessage = document.getElementById('error-message');
    const closeModal = errorModal.querySelector('.close-modal');
    const emptyState = document.getElementById('empty-state');

    const actionButtons = [geolocateBtn, useCoordinatesBtn, searchCityBtn, predictDiseaseBtn];
    const show = (el) => el && el.classList.remove('d-none');
    const hide = (el) => el && el.classList.add('d-none');

    // Weather data storage
    let currentWeatherData = null;
    // Which panel to restore if a request fails
    let lastPanel = emptyState;

    // Event listeners
    geolocateBtn.addEventListener('click', getUserLocation);
    useCoordinatesBtn.addEventListener('click', () => {
        const [lat, lon] = latLonSpan.dataset.coords.split(',');
        getWeatherByCoords(lat, lon);
    });

    searchCityBtn.addEventListener('click', () => {
        const city = cityInput.value.trim();
        if (city) {
            getWeatherByCity(city);
        } else {
            showError('Please enter a city name.');
            cityInput.focus();
        }
    });

    cityInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            searchCityBtn.click();
        }
    });

    predictDiseaseBtn.addEventListener('click', predictDisease);
    newPredictionBtn.addEventListener('click', resetToPrediction);
    closeModal.addEventListener('click', () => hide(errorModal));

    // Get user's location
    function getUserLocation() {
        if (!navigator.geolocation) {
            showError('Geolocation is not supported by this browser.');
            return;
        }
        showLoading('Getting your location...', geolocateBtn, false);

        navigator.geolocation.getCurrentPosition(
            (position) => {
                const lat = position.coords.latitude.toFixed(4);
                const lon = position.coords.longitude.toFixed(4);

                latLonSpan.textContent = `Lat: ${lat}, Lon: ${lon}`;
                latLonSpan.dataset.coords = `${lat},${lon}`;
                show(coordinatesDiv);
                hideLoading();
            },
            (error) => {
                hideLoading();
                let errorMsg = 'Unable to retrieve your location.';

                switch (error.code) {
                    case error.PERMISSION_DENIED:
                        errorMsg = 'Location access denied. Please enable location permissions or search by city.';
                        break;
                    case error.POSITION_UNAVAILABLE:
                        errorMsg = 'Location information is unavailable.';
                        break;
                    case error.TIMEOUT:
                        errorMsg = 'Location request timed out.';
                        break;
                }

                showError(errorMsg);
            }
        );
    }

    function postJSON(url, body, fallbackMsg) {
        return fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        }).then((response) => {
            if (!response.ok) {
                return response.json()
                    .catch(() => ({}))
                    .then((data) => { throw new Error(data.error || fallbackMsg); });
            }
            return response.json();
        });
    }

    function fetchWeather(body, triggerBtn) {
        showLoading('Fetching weather data...', triggerBtn);
        postJSON('/get_weather', body, 'Failed to fetch weather data')
            .then((data) => {
                hideLoading();
                displayWeatherData(data);
            })
            .catch((error) => {
                hideLoading();
                showError(error.message);
            });
    }

    // Get weather by coordinates
    function getWeatherByCoords(lat, lon) {
        fetchWeather({ lat, lon }, useCoordinatesBtn);
    }

    // Get weather by city name
    function getWeatherByCity(city) {
        fetchWeather({ city }, searchCityBtn);
    }

    // Format date and time
    function formatDateTime() {
        const now = new Date();
        const options = {
            weekday: 'long',
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        };
        return now.toLocaleDateString(undefined, options);
    }

    function fillList(listEl, items, emptyText) {
        listEl.innerHTML = '';
        if (!items.length) items = [emptyText];
        items.forEach((text) => {
            const li = document.createElement('li');
            li.textContent = text;
            listEl.appendChild(li);
        });
    }

    // Display weather data
    function displayWeatherData(data) {
        currentWeatherData = data;

        const weather = data.weather;
        const recommendations = data.farming_recommendations || {};

        document.getElementById('location-name').textContent = `${weather.name}, ${weather.sys.country}`;
        document.getElementById('date-time').textContent = formatDateTime();

        const iconCode = weather.weather[0].icon;
        const iconImg = document.getElementById('weather-icon-img');
        iconImg.src = `https://openweathermap.org/img/wn/${iconCode}@2x.png`;
        iconImg.alt = weather.weather[0].description || 'Weather icon';

        document.getElementById('temperature').textContent = `${weather.main.temp.toFixed(1)}°C`;
        document.getElementById('humidity').textContent = `${weather.main.humidity}%`;
        document.getElementById('wind-speed').textContent = `${weather.wind.speed} m/s`;

        let precipitationText = '0 mm';
        if (weather.rain) {
            precipitationText = `${weather.rain['1h'] || 0} mm`;
        } else if (weather.snow) {
            precipitationText = `${weather.snow['1h'] || 0} mm`;
        }
        document.getElementById('precipitation').textContent = precipitationText;

        fillList(
            document.getElementById('farming-recommendations-list'),
            Object.values(recommendations),
            'No specific recommendations for current conditions.'
        );

        hide(emptyState);
        hide(predictionSection);
        show(weatherSection);
        lastPanel = weatherSection;
        weatherSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // Predict disease based on weather data
    function predictDisease() {
        if (!currentWeatherData) {
            showError('Weather data not available. Please fetch weather data first.');
            return;
        }

        showLoading('Analyzing disease risk...', predictDiseaseBtn);

        const weather = currentWeatherData.weather;
        const predictionData = {
            temp: weather.main.temp,
            humidity: weather.main.humidity,
            wind_speed: weather.wind.speed,
            precipitation: weather.rain ? (weather.rain['1h'] || 0) : 0
        };

        postJSON('/predict_disease', predictionData, 'Failed to predict disease')
            .then((data) => {
                hideLoading();
                displayPredictionResults(data);
            })
            .catch((error) => {
                hideLoading();
                showError(error.message);
            });
    }

    // Display prediction results
    function displayPredictionResults(data) {
        const disease = data.predicted_disease;
        const confidence = data.confidence * 100;
        const recommendations = data.recommendations || [];

        document.getElementById('predicted-disease').textContent = disease;

        const statusIndicator = document.getElementById('prediction-result-status');
        statusIndicator.className = 'status-indicator';

        const riskLevel = document.getElementById('risk-level');
        riskLevel.className = 'level';

        if (disease === 'Healthy') {
            statusIndicator.classList.add('status-healthy');
            statusIndicator.innerHTML = '<i class="fas fa-check-circle"></i>';
            riskLevel.classList.add('risk-low');
        } else if (confidence > 80) {
            statusIndicator.classList.add('status-danger');
            statusIndicator.innerHTML = '<i class="fas fa-exclamation-circle"></i>';
            riskLevel.classList.add('risk-high');
        } else {
            statusIndicator.classList.add('status-warning');
            statusIndicator.innerHTML = '<i class="fas fa-exclamation-triangle"></i>';
            riskLevel.classList.add('risk-medium');
        }

        // Animate the meter from 0
        riskLevel.style.width = '0';
        requestAnimationFrame(() => {
            requestAnimationFrame(() => { riskLevel.style.width = `${confidence}%`; });
        });

        document.getElementById('confidence-percentage').textContent = `${confidence.toFixed(1)}%`;

        fillList(
            document.getElementById('disease-recommendations-list'),
            recommendations,
            'No specific recommendations available.'
        );

        hide(weatherSection);
        show(predictionSection);
        lastPanel = predictionSection;
        predictionSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // Go back to the weather view for a new prediction
    function resetToPrediction() {
        show(weatherSection);
        hide(predictionSection);
        lastPanel = weatherSection;
        weatherSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // Loading state: disable all action buttons, spinner on the one clicked,
    // and (optionally) swap the results panel for the loading card.
    function showLoading(message, triggerBtn, replacePanel = true) {
        hide(errorModal);
        loadingText.textContent = message || 'Loading...';
        actionButtons.forEach((btn) => { btn.disabled = true; });
        if (triggerBtn) {
            const label = triggerBtn.querySelector('.btn-label');
            if (label) {
                triggerBtn.dataset.label = label.innerHTML;
                label.innerHTML = '<span class="spinner-border spinner-border-sm" aria-hidden="true"></span>'
                    + (triggerBtn === searchCityBtn ? '' : ' Please wait');
            }
            triggerBtn.dataset.busy = '1';
        }
        if (replacePanel) {
            [emptyState, weatherSection, predictionSection].forEach(hide);
            show(loadingOverlay);
        }
    }

    function hideLoading() {
        actionButtons.forEach((btn) => {
            btn.disabled = false;
            if (btn.dataset.busy) {
                const label = btn.querySelector('.btn-label');
                if (label && btn.dataset.label) label.innerHTML = btn.dataset.label;
                delete btn.dataset.busy;
            }
        });
        if (!loadingOverlay.classList.contains('d-none')) {
            hide(loadingOverlay);
            show(lastPanel);
        }
    }

    // Show an inline error alert above the results
    function showError(message) {
        errorMessage.textContent = message;
        show(errorModal);
        errorModal.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
});
