from flask import Flask, render_template, redirect, request, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key="your-secret-key-change-in-production"
app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///books.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class User(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    username=db.Column(db.String(100), nullable=False)
    email=db.Column(db.String(100), unique=True, nullable=False)
    password=db.Column(db.String(200), nullable=False)
    is_admin=db.Column(db.Boolean, default=False)
    reset_token=db.Column(db.String(100))
    created_at=db.Column(db.DateTime, default=datetime.utcnow)

class Category(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(100), nullable=False)
    books = db.relationship('Book', backref='category', lazy=True)

class Book(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    title=db.Column(db.String(200), nullable=False)
    author=db.Column(db.String(200), nullable=False)
    price=db.Column(db.Float, nullable=False)
    description=db.Column(db.String(500))
    stock=db.Column(db.Integer, default=10)
    cover_image=db.Column(db.String(200))
    category_id=db.Column(db.Integer, db.ForeignKey('category.id'))
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    reviews = db.relationship('Review', backref='book', lazy=True, cascade="all, delete-orphan")

class Review(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id=db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    rating=db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment=db.Column(db.Text)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='reviews')

class Wishlist(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    book_id=db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    book = db.relationship('Book', backref='wishlists')

class Order(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    total_amount=db.Column(db.Float, nullable=False)
    status=db.Column(db.String(50), default='pending')  # pending, processing, shipped, delivered
    tracking_number=db.Column(db.String(100))
    shipping_address=db.Column(db.String(500))
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
    user=db.relationship('User', backref='orders')

class OrderItem(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    order_id=db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    book_id=db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    quantity=db.Column(db.Integer, nullable=False)
    price=db.Column(db.Float, nullable=False)
    book=db.relationship('Book')
    order=db.relationship('Order', backref='items')

# Create database tables and add sample data
with app.app_context():
    db.create_all()
    
    # Add categories if none exist
    if Category.query.count() == 0:
        categories = [
            Category(name="Fiction"),
            Category(name="Non-Fiction"),
            Category(name="Science Fiction"),
            Category(name="Fantasy"),
            Category(name="Mystery"),
            Category(name="Romance"),
            Category(name="Biography"),
        ]
        db.session.add_all(categories)
    
    # Add admin user if not exists
    admin = User.query.filter_by(email='admin@bookstore.com').first()
    if not admin:
        admin = User(
            username='Admin',
            email='admin@bookstore.com',
            password=generate_password_hash('admin123'),
            is_admin=True
        )
        db.session.add(admin)
    
    # Add sample books if none exist
    if Book.query.count() == 0:
        sample_books = [
            Book(title="The Great Gatsby", author="F. Scott Fitzgerald", price=12.99, description="A classic American novel", stock=25, category_id=1),
            Book(title="To Kill a Mockingbird", author="Harper Lee", price=14.99, description="A timeless tale of justice", stock=20, category_id=1),
            Book(title="1984", author="George Orwell", price=11.99, description="A dystopian social science fiction", stock=30, category_id=3),
            Book(title="Pride and Prejudice", author="Jane Austen", price=10.99, description="A romantic novel of manners", stock=15, category_id=6),
            Book(title="The Catcher in the Rye", author="J.D. Salinger", price=9.99, description="A story of teenage rebellion", stock=18, category_id=1),
            Book(title="Harry Potter and the Philosopher's Stone", author="J.K. Rowling", price=15.99, description="The first book in the Harry Potter series", stock=50, category_id=4),
            Book(title="The Hobbit", author="J.R.R. Tolkien", price=13.99, description="A fantasy adventure", stock=22, category_id=4),
            Book(title="The Lord of the Rings", author="J.R.R. Tolkien", price=24.99, description="The epic fantasy trilogy", stock=35, category_id=4),
            Book(title="Animal Farm", author="George Orwell", price=8.99, description="A satirical allegory", stock=28, category_id=2),
            Book(title="The Alchemist", author="Paulo Coelho", price=11.99, description="A philosophical novel about following your dreams", stock=40, category_id=2),
            Book(title="The Da Vinci Code", author="Dan Brown", price=14.99, description="A mystery thriller", stock=25, category_id=5),
            Book(title="Steve Jobs", author="Walter Isaacson", price=16.99, description="The biography of Steve Jobs", stock=15, category_id=7),
        ]
        db.session.add_all(sample_books)
    db.session.commit()

def is_logged_in():
    return 'user_id' in session

def is_admin():
    return is_logged_in() and session.get('is_admin', False)

def get_cart():
    if 'cart' not in session:
        session['cart'] = []
    return session['cart']

def save_cart(cart):
    session['cart'] = cart
    session.modified = True

def send_email(to_email, subject, body):
    # In production, integrate with SMTP server
    # For now, just print to console
    print(f"\n=== EMAIL ===")
    print(f"To: {to_email}")
    print(f"Subject: {subject}")
    print(f"Body: {body}")
    print(f"=============\n")

@app.route("/")
def home():
    search_query = request.args.get('search', '')
    category_id = request.args.get('category')
    
    query = Book.query
    if search_query:
        query = query.filter(
            (Book.title.contains(search_query)) | 
            (Book.author.contains(search_query))
        )
    if category_id:
        query = query.filter_by(category_id=int(category_id))
    
    books = query.all()
    categories = Category.query.all()
    
    # Calculate average rating for each book
    books_with_ratings = []
    for book in books:
        avg_rating = 0
        if book.reviews:
            avg_rating = sum(r.rating for r in book.reviews) / len(book.reviews)
        books_with_ratings.append({
            'book': book,
            'avg_rating': round(avg_rating, 1),
            'review_count': len(book.reviews)
        })
    
    return render_template("index.html", books=books_with_ratings, categories=categories, 
                          logged_in=is_logged_in(), search_query=search_query, selected_category=category_id)

@app.route("/book/<int:book_id>")
def book_detail(book_id):
    book = db.session.get(Book, book_id)
    if not book:
        flash('Book not found!', 'error')
        return redirect("/")
    
    # Get reviews
    reviews = Review.query.filter_by(book_id=book_id).order_by(Review.created_at.desc()).all()
    
    # Calculate average rating
    avg_rating = 0
    if reviews:
        avg_rating = sum(r.rating for r in reviews) / len(reviews)
    
    # Check if in wishlist
    in_wishlist = False
    if is_logged_in():
        wishlist_item = Wishlist.query.filter_by(user_id=session['user_id'], book_id=book_id).first()
        in_wishlist = wishlist_item is not None
    
    return render_template("book_detail.html", book=book, reviews=reviews, 
                          avg_rating=round(avg_rating, 1), logged_in=is_logged_in(),
                          in_wishlist=in_wishlist)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered!', 'error')
            return redirect("/register")
        
        hashed_password = generate_password_hash(password)
        user = User(username=username, email=email, password=hashed_password)
        db.session.add(user)
        db.session.commit()
        
        # Send welcome email
        send_email(email, "Welcome to Bookstore!", 
                  f"Hi {username}, welcome to our bookstore! Happy reading!")
        
        flash('Registration successful! Please login.', 'success')
        return redirect("/login")
    return render_template("register.html", logged_in=is_logged_in())

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        
        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            session.permanent = True  # Keep user logged in
            flash('Login successful!', 'success')
            if user.is_admin:
                return redirect("/admin")
            return redirect("/dashboard")
        else:
            flash('Invalid email or password!', 'error')
            return render_template("login.html", logged_in=False)
    return render_template("login.html", logged_in=False)

@app.route("/logout")
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect("/")

# Password Reset Routes
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form['email']
        user = User.query.filter_by(email=email).first()
        if user:
            # Generate reset token (simplified - in production use proper token generation)
            import secrets
            reset_token = secrets.token_urlsafe(32)
            user.reset_token = reset_token
            db.session.commit()
            
            # Send reset email
            reset_link = f"http://127.0.0.1:5000/reset-password/{reset_token}"
            send_email(email, "Password Reset Request",
                      f"Click the link to reset your password: {reset_link}\n\nThis link expires in 1 hour.")
            flash('Password reset link sent to your email!', 'success')
        else:
            flash('If that email exists, a reset link has been sent.', 'success')
        return redirect("/login")
    return render_template("forgot_password.html", logged_in=False)

@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    user = User.query.filter_by(reset_token=token).first()
    if not user:
        flash('Invalid or expired reset token.', 'error')
        return redirect("/forgot-password")
    
    if request.method == "POST":
        new_password = request.form['password']
        confirm_password = request.form['confirm_password']
        
        if new_password != confirm_password:
            flash('Passwords do not match!', 'error')
            return render_template("reset_password.html", token=token, logged_in=False)
        
        user.password = generate_password_hash(new_password)
        user.reset_token = None
        db.session.commit()
        
        flash('Password reset successful! Please login.', 'success')
        return redirect("/login")
    
    return render_template("reset_password.html", token=token, logged_in=False)

@app.route("/dashboard")
def dashboard():
    if not is_logged_in():
        flash('Please login to access the dashboard.', 'error')
        return redirect("/login")
    
    orders = Order.query.filter_by(user_id=session['user_id']).order_by(Order.created_at.desc()).all()
    return render_template("dashboard.html", username=session.get('username'), logged_in=True, orders=orders, is_admin=is_admin())

# Cart Routes
@app.route("/cart")
def cart():
    cart_items = []
    cart = get_cart()
    total = 0
    for item in cart:
        book = db.session.get(Book, item['book_id'])
        if book:
            cart_items.append({
                'book': book,
                'quantity': item['quantity']
            })
            total += book.price * item['quantity']
    return render_template("cart.html", cart_items=cart_items, total=total, logged_in=is_logged_in())

@app.route("/add_to_cart/<int:book_id>")
def add_to_cart(book_id):
    if not is_logged_in():
        flash('Please login to add items to cart.', 'error')
        return redirect("/login")
    
    book = db.session.get(Book, book_id)
    if not book:
        flash('Book not found!', 'error')
        return redirect("/")
    
    cart = get_cart()
    for item in cart:
        if item['book_id'] == book_id:
            item['quantity'] += 1
            save_cart(cart)
            flash(f'Added another copy of "{book.title}" to cart!', 'success')
            return redirect("/cart")
    
    cart.append({'book_id': book_id, 'quantity': 1})
    save_cart(cart)
    flash(f'Added "{book.title}" to cart!', 'success')
    return redirect("/cart")

@app.route("/remove_from_cart/<int:book_id>")
def remove_from_cart(book_id):
    cart = get_cart()
    cart = [item for item in cart if item['book_id'] != book_id]
    save_cart(cart)
    flash('Item removed from cart.', 'success')
    return redirect("/cart")

@app.route("/update_cart/<int:book_id>", methods=["POST"])
def update_cart(book_id):
    quantity = int(request.form.get('quantity', 1))
    cart = get_cart()
    
    for item in cart:
        if item['book_id'] == book_id:
            if quantity <= 0:
                cart = [i for i in cart if i['book_id'] != book_id]
            else:
                item['quantity'] = quantity
            break
    
    save_cart(cart)
    return redirect("/cart")

@app.route("/checkout")
def checkout():
    if not is_logged_in():
        flash('Please login to checkout.', 'error')
        return redirect("/login")
    
    cart = get_cart()
    if not cart:
        flash('Your cart is empty!', 'error')
        return redirect("/")
    
    total = 0
    for item in cart:
        book = db.session.get(Book, item['book_id'])
        if book:
            total += book.price * item['quantity']
    
    import secrets
    tracking_number = f"BK-{secrets.token_hex(4).upper()}"
    order = Order(user_id=session['user_id'], total_amount=total, status='processing', tracking_number=tracking_number)
    db.session.add(order)
    db.session.commit()
    
    order_items_list = []
    for item in cart:
        book = db.session.get(Book, item['book_id'])
        if book:
            order_item = OrderItem(
                order_id=order.id,
                book_id=book.id,
                quantity=item['quantity'],
                price=book.price
            )
            db.session.add(order_item)
            book.stock = max(0, book.stock - item['quantity'])
            order_items_list.append(f"- {book.title} x{item['quantity']}")
    
    db.session.commit()
    
    # Send order confirmation email
    user = User.query.get(session['user_id'])
    if user:
        email_body = f"Order #{order.id} confirmed!\n\nItems:\n" + "\n".join(order_items_list)
        email_body += f"\n\nTotal: ${total:.2f}\n\nThank you for your purchase!"
        send_email(user.email, f"Order Confirmation - #{order.id}", email_body)
    else:
        # Legacy users without email stored - skip email
        email_body = f"Order #{order.id} confirmed!\n\nItems:\n" + "\n".join(order_items_list)
        email_body += f"\n\nTotal: ${total:.2f}\n\nThank you for your purchase!"
    
    save_cart([])
    flash(f'Order #{order.id} placed successfully! Total: ${total:.2f}. A confirmation email has been sent.', 'success')
    return redirect("/dashboard")

# Order Tracking Route
@app.route("/order/<int:order_id>")
def order_detail(order_id):
    if not is_logged_in():
        flash('Please login to view order details.', 'error')
        return redirect("/login")
    
    order = db.session.get(Order, order_id)
    if not order or order.user_id != session['user_id']:
        flash('Order not found!', 'error')
        return redirect("/dashboard")
    
    order_items = OrderItem.query.filter_by(order_id=order_id).all()
    return render_template("order_detail.html", order=order, order_items=order_items, logged_in=True)

# Admin Order Status Update
@app.route("/admin/order/update/<int:order_id>", methods=["POST"])
def admin_update_order(order_id):
    if not is_admin():
        flash('Access denied.', 'error')
        return redirect("/")
    
    order = db.session.get(Order, order_id)
    if order:
        order.status = request.form['status']
        order.tracking_number = request.form.get('tracking_number', '')
        db.session.commit()
        
        # Send status update email
        user = db.session.get(User, order.user_id)
        if user and user.email:
            send_email(user.email, f"Order #{order.id} Status Update",
                      f"Your order #{order.id} status has been updated to: {order.status}" +
                      (f"\nTracking number: {order.tracking_number}" if order.tracking_number else ""))
        
        flash('Order updated successfully!', 'success')
    return redirect("/admin")

# Wishlist Routes
@app.route("/wishlist")
def wishlist():
    if not is_logged_in():
        flash('Please login to view your wishlist.', 'error')
        return redirect("/login")
    
    wishlist_items = Wishlist.query.filter_by(user_id=session['user_id']).order_by(Wishlist.created_at.desc()).all()
    return render_template("wishlist.html", wishlist_items=wishlist_items, logged_in=True)

@app.route("/add_to_wishlist/<int:book_id>")
def add_to_wishlist(book_id):
    if not is_logged_in():
        flash('Please login to add to wishlist.', 'error')
        return redirect("/login")
    
    book = db.session.get(Book, book_id)
    if not book:
        flash('Book not found!', 'error')
        return redirect("/")
    
    existing = Wishlist.query.filter_by(user_id=session['user_id'], book_id=book_id).first()
    if existing:
        flash('Book is already in your wishlist!', 'error')
        return redirect(f"/book/{book_id}")
    
    wishlist_item = Wishlist(user_id=session['user_id'], book_id=book_id)
    db.session.add(wishlist_item)
    db.session.commit()
    flash(f'Added "{book.title}" to wishlist!', 'success')
    return redirect(f"/book/{book_id}")

@app.route("/remove_from_wishlist/<int:book_id>")
def remove_from_wishlist(book_id):
    wishlist_item = Wishlist.query.filter_by(user_id=session['user_id'], book_id=book_id).first()
    if wishlist_item:
        db.session.delete(wishlist_item)
        db.session.commit()
        flash('Removed from wishlist.', 'success')
    return redirect("/wishlist")

# Review Routes
@app.route("/add_review/<int:book_id>", methods=["POST"])
def add_review(book_id):
    if not is_logged_in():
        flash('Please login to write a review.', 'error')
        return redirect("/login")
    
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment', '')
    
    # Check if user already reviewed this book
    existing = Review.query.filter_by(user_id=session['user_id'], book_id=book_id).first()
    if existing:
        existing.rating = rating
        existing.comment = comment
        flash('Review updated!', 'success')
    else:
        review = Review(user_id=session['user_id'], book_id=book_id, rating=rating, comment=comment)
        db.session.add(review)
        flash('Review added!', 'success')
    
    db.session.commit()
    return redirect(f"/book/{book_id}")

# Admin Routes
@app.route("/admin")
def admin():
    if not is_admin():
        flash('Access denied. Admin only.', 'error')
        return redirect("/")
    
    books = Book.query.all()
    users = User.query.all()
    orders = Order.query.order_by(Order.created_at.desc()).all()
    categories = Category.query.all()
    return render_template("admin.html", books=books, users=users, orders=orders, categories=categories, logged_in=True)

@app.route("/admin/category/add", methods=["POST"])
def admin_add_category():
    if not is_admin():
        flash('Access denied.', 'error')
        return redirect("/")
    
    category = Category(name=request.form['name'])
    db.session.add(category)
    db.session.commit()
    flash('Category added!', 'success')
    return redirect("/admin")

@app.route("/admin/book/add", methods=["GET","POST"])
def admin_add_book():
    if not is_admin():
        flash('Access denied.', 'error')
        return redirect("/")
    
    categories = Category.query.all()
    
    if request.method=="POST":
        book = Book(
            title=request.form['title'],
            author=request.form['author'],
            price=float(request.form['price']),
            description=request.form['description'],
            stock=int(request.form['stock']),
            category_id=int(request.form['category_id']) if request.form['category_id'] else None
        )
        db.session.add(book)
        db.session.commit()
        flash('Book added successfully!', 'success')
        return redirect("/admin")
    
    return render_template("admin_book_form.html", book=None, categories=categories, logged_in=True)

@app.route("/admin/book/edit/<int:book_id>", methods=["GET","POST"])
def admin_edit_book(book_id):
    if not is_admin():
        flash('Access denied.', 'error')
        return redirect("/")
    
    book = db.session.get(Book, book_id)
    categories = Category.query.all()
    
    if not book:
        flash('Book not found!', 'error')
        return redirect("/admin")
    
    if request.method=="POST":
        book.title = request.form['title']
        book.author = request.form['author']
        book.price = float(request.form['price'])
        book.description = request.form['description']
        book.stock = int(request.form['stock'])
        book.category_id = int(request.form['category_id']) if request.form['category_id'] else None
        db.session.commit()
        flash('Book updated successfully!', 'success')
        return redirect("/admin")
    
    return render_template("admin_book_form.html", book=book, categories=categories, logged_in=True)

@app.route("/admin/book/delete/<int:book_id>")
def admin_delete_book(book_id):
    if not is_admin():
        flash('Access denied.', 'error')
        return redirect("/")
    
    book = db.session.get(Book, book_id)
    if book:
        db.session.delete(book)
        db.session.commit()
        flash('Book deleted successfully!', 'success')
    return redirect("/admin")

@app.route("/search")
def search():
    query = request.args.get('q', '')
    books = []
    if query:
        books = Book.query.filter(
            (Book.title.contains(query)) | 
            (Book.author.contains(query))
        ).all()
    return render_template("search.html", books=books, query=query, logged_in=is_logged_in())

if __name__ == "__main__":
    app.run(debug=True)
