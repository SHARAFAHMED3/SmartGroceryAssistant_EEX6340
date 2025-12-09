from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from groceries import GroceryManager
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'supersecretkey'

manager = GroceryManager()

@app.route('/')
def index():
    manager.load_data()
    groceries = manager.groceries
    expiring_items = manager.get_expiring_items()
    # Combine both prediction types
    restock_preds = manager.get_restock_predictions()
    freq_preds = manager.get_frequency_predictions()
    
    # Merge predictions (simple concatenation for now, could be smarter)
    all_predictions = restock_preds + [p for p in freq_preds if p['name'] not in [r['name'] for r in restock_preds]]
    
    cart = session.get('cart', [])
    
    return render_template('index.html', 
                           groceries=groceries, 
                           expiring_items=expiring_items, 
                           predictions=all_predictions,
                           cart=cart)

@app.route('/check_item', methods=['POST'])
def check_item():
    data = request.json
    name = data.get('name')
    
    # 1. Check Duplicate
    if manager.find_item(name):
        return jsonify({
            'status': 'duplicate',
            'message': f"'{name}' is already in your list. Do you want to add it anyway?"
        })
        
    # 2. Check AI Alternative
    alternative, health_info = manager.get_ai_suggestions(name)
    if alternative and alternative.lower() != name.lower():
        return jsonify({
            'status': 'alternative',
            'original': name,
            'alternative': alternative,
            'benefit': health_info,
            'message': f"AI Suggestion: '{alternative}' is a healthier option!"
        })
        
    return jsonify({'status': 'ok'})

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    name = request.form.get('name')
    expiry = request.form.get('expiry')
    check_expiry = request.form.get('check_expiry') == 'true'
    
    if not name or not expiry:
        flash('Missing name or expiry.', 'danger')
        return redirect(url_for('index'))

    cart = session.get('cart', [])
    cart.append({'name': name, 'expiry': expiry, 'check_expiry': check_expiry})
    session['cart'] = cart
    
    flash(f"Added {name} to cart.", 'success')
    return redirect(url_for('index'))

@app.route('/remove_from_cart/<int:index>')
def remove_from_cart(index):
    cart = session.get('cart', [])
    if 0 <= index < len(cart):
        removed = cart.pop(index)
        session['cart'] = cart
        flash(f"Removed {removed['name']} from cart.", 'info')
    return redirect(url_for('index'))

@app.route('/buy')
def buy():
    cart = session.get('cart', [])
    if not cart:
        flash("Cart is empty!", 'warning')
        return redirect(url_for('index'))
        
    count = 0
    for item in cart:
        manager.add_item(item['name'], item['expiry'], item.get('check_expiry', False))
        count += 1
        
    session['cart'] = [] # Clear cart
    flash(f"Bought {count} items successfully!", 'success')
    return redirect(url_for('index'))

@app.route('/delete/<name>')
def delete_item(name):
    manager.delete_item(name)
    flash(f"Deleted {name}.", 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
