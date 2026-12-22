"""Shop: products, product reviews, cart and checkout."""
from datetime import datetime

from bson import ObjectId
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.db.shop import get_product_by_id, get_reviews_by_product, products_collection, reviews_collection

bp = Blueprint("shop", __name__)


# Helper function to get cart from session
def get_cart():
    if 'cart' not in session:
        session['cart'] = {}
    return session['cart']

def get_cart_count():
    return sum(item['quantity'] for item in session.get('cart', {}).values())

@bp.route('/shop')
def shop():
    # Get recommended products (highest rated)
    recommended_products = list(products_collection.find().sort('rating', -1).limit(8))
    
    # Get featured products (random selection)
    featured_products = list(products_collection.aggregate([
        {'$sample': {'size': 4}}
    ]))
    
    return render_template(
        'shop/index.html',
        recommended_products=recommended_products,
        featured_products=featured_products,
        cart_count=get_cart_count(),
        now=datetime.now()
    )


@bp.route('/products')
def products():
    # Get filter parameters
    category = request.args.get('category')
    min_price = float(request.args.get('min_price', 0))
    max_price = float(request.args.get('max_price', 10000))
    search = request.args.get('search', '')
    
    # Build query based on filters
    query = {
        'price': {'$gte': min_price, '$lte': max_price}
    }
    
    if category:
        query['category'] = category
    
    if search:
        query['$or'] = [
            {'name': {'$regex': search, '$options': 'i'}},
            {'description': {'$regex': search, '$options': 'i'}}
        ]
    
    products = list(products_collection.find(query))
    
    # Get unique categories for filter
    categories = products_collection.distinct('category')
    
    return render_template(
        'shop/products.html',
        products=products,
        categories=categories,
        selected_category=category,
        min_price=min_price,
        max_price=max_price,
        search=search,
        cart_count=get_cart_count(),
        now=datetime.now()
    )

@bp.route('/product/<product_id>')
def product_detail(product_id):
    try:
        product = get_product_by_id(product_id)
        
        if not product:
            flash('Product not found', 'warning')
            return redirect(url_for('shop.products'))
        
        # Get product reviews
        reviews = get_reviews_by_product(product_id)
        
        # Get recommended products (same category)
        recommended_products = list(products_collection.find({
            'category': product['category'],
            '_id': {'$ne': ObjectId(product_id)}
        }).limit(4))
        
        return render_template(
            'shop/product_detail.html',
            product=product,
            reviews=reviews,
            recommended_products=recommended_products,
            cart_count=get_cart_count(),
            now=datetime.now()
        )
    except:
        flash('Invalid product ID', 'warning')
        return redirect(url_for('shop.products'))

@bp.route('/cart')
def cart():
    cart = get_cart()
    cart_items = []
    subtotal = 0
    
    if cart:
        for product_id, item in cart.items():
            product = get_product_by_id(product_id)
            
            if product:
                quantity = item.get('quantity', 1)
                item_total = product['price'] * quantity
                subtotal += item_total
                
                cart_items.append({
                    '_id': product['_id'],
                    'name': product['name'],
                    'price': product['price'],
                    'image': product['image'],
                    'quantity': quantity,
                    'item_total': item_total
                })
    
    shipping = 10 if subtotal > 0 else 0
    total = subtotal + shipping
    
    return render_template(
        'shop/cart.html',
        cart_items=cart_items,
        subtotal=subtotal,
        shipping=shipping,
        total=total,
        cart_count=get_cart_count(),
        now=datetime.now()
    )

@bp.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if request.method == 'POST':
        # Process checkout (in a real app, you'd handle payment here)
        session['cart'] = {}
        flash('Order placed successfully!', 'success')
        return redirect(url_for('shop.order_confirmation'))
    
    cart = get_cart()
    cart_items = []
    subtotal = 0
    
    if not cart:
        flash('Your cart is empty', 'warning')
        return redirect(url_for('shop.cart'))
    
    for product_id, item in cart.items():
        product = get_product_by_id(product_id)
        
        if product:
            quantity = item.get('quantity', 1)
            item_total = product['price'] * quantity
            subtotal += item_total
            
            cart_items.append({
                '_id': product['_id'],
                'name': product['name'],
                'price': product['price'],
                'image': product['image'],
                'quantity': quantity,
                'item_total': item_total
            })
    
    shipping = 10 if subtotal > 0 else 0
    total = subtotal + shipping
    
    return render_template(
        'shop/checkout.html',
        cart_items=cart_items,
        subtotal=subtotal,
        shipping=shipping,
        total=total,
        cart_count=get_cart_count(),
        now=datetime.now()
    )

@bp.route('/order-confirmation')
def order_confirmation():
    return render_template(
        'shop/order_confirmation.html',
        cart_count=get_cart_count(),
        now=datetime.now()
    )

@bp.route('/add-to-cart/<product_id>', methods=['POST'])
def add_to_cart(product_id):
    cart = get_cart()
    quantity = int(request.form.get('quantity', 1))
    
    if product_id in cart:
        cart[product_id]['quantity'] += quantity
    else:
        cart[product_id] = {'quantity': quantity}
    
    session['cart'] = cart
    flash('Added to your cart.', 'success')
    # Go back to the page the button was on (only local paths are allowed)
    next_url = request.form.get('next', '')
    if next_url.startswith('/') and not next_url.startswith('//'):
        return redirect(next_url)
    return redirect(url_for('shop.product_detail', product_id=product_id))

@bp.route('/update-cart/<product_id>', methods=['POST'])
def update_cart(product_id):
    cart = get_cart()
    quantity = int(request.form.get('quantity', 1))
    
    if quantity > 0:
        cart[product_id]['quantity'] = quantity
    else:
        del cart[product_id]
    
    session['cart'] = cart
    return redirect(url_for('shop.cart'))

@bp.route('/remove-from-cart/<product_id>')
def remove_from_cart(product_id):
    cart = get_cart()
    
    if product_id in cart:
        del cart[product_id]
        session['cart'] = cart
    
    return redirect(url_for('shop.cart'))

@bp.route('/add-review/<product_id>', methods=['POST'])
def add_review(product_id):
    if 'user_id' not in session:
        flash('Please login to add a review', 'warning')
        return redirect(url_for('auth.login'))
    
    try:
        rating = int(request.form.get('rating'))
        comment = request.form.get('comment')
        
        if not rating or rating < 1 or rating > 5:
            flash('Please select a valid rating', 'warning')
            return redirect(url_for('shop.product_detail', product_id=product_id))
        
        if not comment.strip():
            flash('Please write a review comment', 'warning')
            return redirect(url_for('shop.product_detail', product_id=product_id))
        
        # Create review document
        review_data = {
            'product_id': ObjectId(product_id),
            'user_id': ObjectId(session['user_id']),
            'rating': rating,
            'comment': comment,
            'created_at': datetime.utcnow()
        }
        
        # Insert review
        reviews_collection.insert_one(review_data)
        
        # Update product rating
        reviews = list(reviews_collection.find({'product_id': ObjectId(product_id)}))
        if reviews:
            avg_rating = sum(review['rating'] for review in reviews) / len(reviews)
            products_collection.update_one(
                {'_id': ObjectId(product_id)},
                {
                    '$set': {
                        'rating': avg_rating,
                        'review_count': len(reviews)
                    }
                }
            )
        
        flash('Review added successfully!', 'success')
        return redirect(url_for('shop.product_detail', product_id=product_id))
        
    except Exception as e:
        print(f"Error adding review: {e}")
        flash('An error occurred while adding your review', 'danger')
        return redirect(url_for('shop.product_detail', product_id=product_id))
