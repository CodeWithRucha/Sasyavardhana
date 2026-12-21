"""Disease detection from photos: grape leaves and apples."""
import base64
import os

import numpy as np
from flask import Blueprint, jsonify, render_template, request, url_for
from werkzeug.utils import secure_filename

from app.config import Config
from app.ml.disease_info import class_names, class_namesgrape, disease_info
from app.ml.image_checks import is_apple_image, is_grape_leaf_image, preprocess_image
from app.ml.loader import get_apple_disease_model, get_grape_disease_model

bp = Blueprint("disease", __name__)


@bp.route('/disease-detection')
def indexDis():
    return render_template('disease/selection.html', diseases=class_names)

@bp.route('/disease-grape')
def grapeDis():
    return render_template('disease/grape.html', diseases=class_names)

@bp.route('/disease-apple')
def appleDis():
    return render_template('disease/apple.html', diseases=class_names)

@bp.route('/predict', methods=['POST','GET'])
def predict():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part', 'is_leaf': False})
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No selected file', 'is_leaf': False})
    
    if file:
        # Check if it's an image file
        allowed_extensions = {'png', 'jpg', 'jpeg'}
        if '.' not in file.filename or file.filename.rsplit('.', 1)[1].lower() not in allowed_extensions:
            return jsonify({
                'error': 'File must be an image (PNG, JPG, JPEG)', 
                'is_leaf': False
            })
        
        # Save the file
        filepath = os.path.join(str(Config.UPLOAD_FOLDER), file.filename)
        file.save(filepath)
        
        # Check if it's a grape leaf
        is_leaf, leaf_message = is_grape_leaf_image(filepath)
        
        if not is_leaf:
            result = {
                'prediction': 'Unsupported',
                'confidence': 0.0,
                'message': leaf_message,
                'is_leaf': False
            }
            return jsonify(result)
        
        # Preprocess and predict
        try:
            img = preprocess_image(filepath)
            pred = get_grape_disease_model().predict(img)[0]
            predicted_class_index = np.argmax(pred)
            predicted_disease = class_names[predicted_class_index]
            confidence = float(pred[predicted_class_index])
            
            # Get disease information
            disease_data = disease_info.get(predicted_disease, {})
            symptoms = disease_data.get('symptoms', [])
            pesticides = disease_data.get('pesticides', [])
            prevention = disease_data.get('prevention', [])
            
            result = {
                'prediction': predicted_disease,
                'confidence': confidence,
                'message': f'This grape leaf appears to have {predicted_disease} with {confidence:.2%} confidence.',
                'is_leaf': True,
                'disease_info': {
                    'symptoms': symptoms,
                    'pesticides': pesticides,
                    'prevention': prevention
                }
            }
            return jsonify(result)
        
        except Exception as e:
            return jsonify({
                'error': str(e), 
                'is_leaf': True
            })

@bp.route('/predictgrape', methods=['POST'])
def predictgrape():
    """
    Handle image upload and prediction.
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'})
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'})
    
    # Save the uploaded file
    filename = secure_filename(file.filename)
    filepath = os.path.join(str(Config.APPLE_UPLOAD_FOLDER), filename)
    file.save(filepath)
    print(f"File saved  {filepath}") 
    # Check if the image is of an apple
    if not is_apple_image(filepath):
        return jsonify({'error': 'Unsupported image. Please upload an image of an apple.'})
   
    # Preprocess the image and make a prediction
    img_array = preprocess_image(filepath)
   
    prediction = get_apple_disease_model().predict(img_array)
    
    predicted_class = np.argmax(prediction)
    
    disease_label = class_namesgrape[predicted_class]
    
    # Get confidence scores for all classes
    confidence_scores = {class_namesgrape[i]: float(prediction[0][i]) for i in range(len(class_namesgrape))}
    
    return jsonify({
        'disease': disease_label, 
        'image_url': url_for('static', filename=f'uploads/{filename}'),
        'confidence': confidence_scores
    })
    


@bp.route('/capture', methods=['POST'])
def capture():
    """
    Handle image capture from the camera.
    """
    try:
        # Get the base64 image data from the request
        data = request.get_json()
        if not data or 'image' not in data:
            return jsonify({'error': 'No image data provided', 'is_leaf': False})
        
        # Decode the base64 image
        image_data = data['image'].split(',')[1]  # Remove the data URL prefix
        image_bytes = base64.b64decode(image_data)
        
        # Save the image temporarily
        filepath = os.path.join(str(Config.UPLOAD_FOLDER), 'capture.jpg')
        with open(filepath, 'wb') as f:
            f.write(image_bytes)
        
        # Check if it's a grape leaf
        is_leaf, leaf_message = is_grape_leaf_image(filepath)
        
        if not is_leaf:
            result = {
                'prediction': 'Unsupported',
                'confidence': 0.0,
                'message': leaf_message,
                'is_leaf': False
            }
            return jsonify(result)
        
        # Preprocess and predict
        img = preprocess_image(filepath)
        pred = get_grape_disease_model().predict(img)[0]
        predicted_class_index = np.argmax(pred)
        predicted_disease = class_names[predicted_class_index]
        confidence = float(pred[predicted_class_index])
        
        # Get disease information
        disease_data = disease_info.get(predicted_disease, {})
        symptoms = disease_data.get('symptoms', [])
        pesticides = disease_data.get('pesticides', [])
        prevention = disease_data.get('prevention', [])
        
        result = {
            'prediction': predicted_disease,
            'confidence': confidence,
            'message': f'This grape leaf appears to have {predicted_disease} with {confidence:.2%} confidence.',
            'is_leaf': True,
            'disease_info': {
                'symptoms': symptoms,
                'pesticides': pesticides,
                'prevention': prevention
            }
        }
        return jsonify(result)
    
    except Exception as e:
        return jsonify({
            'error': str(e), 
            'is_leaf': True
        })
