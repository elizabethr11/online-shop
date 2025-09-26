from flask import Flask, render_template, request, session, redirect, url_for, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, DecimalField, SelectField, HiddenField, PasswordField, BooleanField
from wtforms.validators import DataRequired, Length, NumberRange, ValidationError
from flask_bootstrap import Bootstrap
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required

app = Flask(__name__)
app.config['SECRET_KEY'] = 'top secret password'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///data.sqlite3'
bootstrap = Bootstrap(app)
db = SQLAlchemy(app)
lm = LoginManager(app)
lm.login_view = 'login'

#defining database field types
class Products(db.Model):
    __tablename__ = 'products'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(16), index=True, unique=True)
    price = db.Column(db.Integer)
    description = db.Column(db.Text)
    filename = db.Column(db.String)
    impact = db.Column(db.String)
    extract = db.Column(db.String)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(16), index=True, unique=True)
    password_hash = db.Column(db.String(64))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def verify_password(self, password):
        return check_password_hash(self.password_hash, password)

    @staticmethod
    def register(username, password):
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def __repr__(self):
        return '<User {0}>'.format(self.username)
    
@lm.user_loader
def load_user(id):
    return User.query.get(int(id))

#creating all forms
class BasketForm(FlaskForm):
    basket = DecimalField("Add to basket: ",validators = [DataRequired(), NumberRange(min=1, max=100, message="Enter number required")])
    submit = SubmitField("Submit")

class AddForm(FlaskForm):
    myHiddenField = HiddenField()
    submit = SubmitField("Add to basket")

class RemoveForm(FlaskForm):
    myHiddenField = HiddenField()
    submit = SubmitField("Remove")

class RemoveAll(FlaskForm):
    myHiddenField = HiddenField()
    submit = SubmitField("Empty basket")

class CardForm(FlaskForm):
    card = StringField("Enter card number: ", validators = [DataRequired()])
    cvv = DecimalField("Enter CVV:", validators = [DataRequired(), NumberRange(min=100, max=9999, message="Enter CVV")])
    expmonth = DecimalField("Enter expiry month (1-12): ", validators = [DataRequired(), NumberRange(min=1, max=12, message="Enter month")])
    expyear = DecimalField("Enter expiry year: ", validators = [DataRequired(), NumberRange(min=2025, message="Enter year")])
    submit = SubmitField("Submit")

    def validate_card(self, card):
        card = card.data
        valid_chars = " -1234567890"
        for char in self.card.data:
            if char not in valid_chars:
                raise ValidationError("Only numbers, spaces and dashes allowed when entering card number")
        card = card.replace(" ", "")
        card = card.replace("-", "")
        if len(card) != 16:
            raise ValidationError("Number must be 16 digits")
        
class LoginForm(FlaskForm):
    username = StringField("Username", validators = [DataRequired(), Length(1, 16)])
    password = PasswordField("Password", validators = [DataRequired()])
    remember_me = BooleanField("Remember me")
    submit = SubmitField("Submit")

class RegisterForm(FlaskForm):
    username = StringField("Username", validators = [DataRequired(), Length(1, 16)])
    password = PasswordField("Password", validators = [DataRequired()])
    submit = SubmitField("Register")

    def validate_username(self, username):
        user = username.data
        user = User.query.filter_by(username=user).first()
        if user is not None:
            raise ValidationError("User already exists")

class Sort(FlaskForm):
    sortField = SelectField(u"Sort by:", choices = [("Name"), ("Price"), ("Environmental impact")], validators = [DataRequired()])

class Currency(FlaskForm):
    currency = SelectField(u"Convert to:", choices = [("Pounds"), ("Euros"), ("Dollars")], validators = [DataRequired()])

#no matter which page the user starts with, the basket will be created
def new_session():
    if "basket_items" not in session:
        print("New session",flush=True)
        session["basket_items"] = []

#calculate how many items are in the basket
def basket_total():
    return sum(item[0] for item in session.get("basket_items", [])) if "basket_items" in session else 0

#add specified number of specified item to the basket 
def add_to_basket(addnum, product_id, product_name):
    if len(session["basket_items"]) != 0:
        for item in session["basket_items"]:
            if str(item[1]) == str(product_id) and str(item[2]) == str(product_name):
                item[0] += addnum
                break
        else:
            session["basket_items"].append([addnum, product_id, product_name])
    else:
        session["basket_items"] = [[addnum, product_id, product_name]]
    session.modified = True

#shop home page
@app.route("/", methods=["GET"])
def index():
    new_session()
    basket_count = basket_total()
    sortform = Sort()

    #gives ability to sort items on page by given criteria
    sort_by = request.args.get("sortField", "Name") 
    sortform.sortField.data = sort_by
    if sort_by == "Price":
        product_list = Products.query.order_by(Products.price).all()
    elif sort_by == "Environmental impact":
        product_list = Products.query.order_by(Products.impact).all()
    else:
        product_list = Products.query.order_by(Products.name).all()

    #able to add to basket any item from home page
    forms = {}
    for product in product_list:
        form = AddForm()
        form.myHiddenField.data = product.id
        forms[product.id] = form
    return render_template("index.html", product_list=product_list, sortform=sortform, forms=forms, basket_count=basket_count)

#hovering over image shows product description
@app.route("/product_description/<int:productId>", methods=["GET"])   
def product_description(productId):
    product = Products.query.get_or_404(productId)
    return jsonify({"description": product.description})

#each product has individual page with more info and able to choose how many to add to basket
@app.route("/product/<int:productId>", methods=["GET","POST"])
def singleProductPage(productId):
    new_session()
    basket_count = basket_total()
    form = BasketForm()
    productx = Products.query.filter_by(id=productId).first()
    product_name = productx.name
    product_id = productx.id

    if form.validate_on_submit():
        add_to_basket(int(form.basket.data), product_id, product_name)
        basket_count = basket_total()
        return render_template("addedtobasket.html", product=productx, basket_items=session['basket_items'], chosen_number=form.basket.data, basket_count=basket_count)
    else:
        return render_template("htmlproducts.html", product=productx, form=form, basket_count=basket_count)

#hovering over audio player shows title of song extract is from
@app.route("/product_extract/<int:productId>", methods=["GET"])
def product_extract(productId):
    product = Products.query.get_or_404(productId)
    return jsonify({"extract": product.extract})

#basket page shows all items in basket plus additional options
@app.route("/basket", methods=["GET","POST"])
def basket():
    new_session()
    basket_count = basket_total()
    forms = {}
    total = 0
    currency = Currency()

    #option to see price in pounds/euros/dollars
    convert_to = request.args.get("currency", "Pounds")
    currency.currency.data = convert_to

    #calculate total price of basket
    for items in session["basket_items"]:
        product_id = items[1]
        num_items = items[0]
        product = Products.query.get(product_id)
        total += product.price * num_items

        #remove specific item from the basket
        form = RemoveForm()
        form.myHiddenField.data = product_id
        forms[product_id] = form

    if convert_to == "Euros":
        total = "€" + f'{total*1.16/100:.2f}'
    elif convert_to == "Dollars":
        total = "$" + f'{total*1.34/100:.2f}'
    else:
        total = "£" + f'{total/100:.2f}'

    #remove all items from the basket
    remove_all = RemoveAll()

    return render_template("basket.html", basket_items=session["basket_items"], forms=forms, emptyform=remove_all, totalprice=total, basket_count=basket_count, currency=currency)

#adds item to basket then returns to home page
@app.route("/add_basket", methods=["GET","POST"])
def add_basket():
    form = AddForm()
    if form.validate_on_submit():
        product_id = int(form.myHiddenField.data)
        product = Products.query.get(product_id)
        add_to_basket(1, product.id, product.name)
    return redirect(url_for("index"))

#removes item from basket then returns to basket page
@app.route("/remove_basket", methods=["GET","POST"])
def remove_basket():
    form = RemoveForm()
    if form.validate_on_submit():
        product_id = int(form.myHiddenField.data)

        for item in session["basket_items"]:
            if item[1] == product_id:
                session["basket_items"].remove(item) 
                session.modified = True
                break
    return redirect(url_for("basket"))

#empties basket and returns to basket page
@app.route("/empty_basket", methods=["GET","POST"])
def empty_basket():
    remove_all = RemoveAll()
    if remove_all.validate_on_submit():
        session["basket_items"] = []
        session.modified = True
    return redirect(url_for("basket"))

#checkout page, if form successfuly submits then shows successful, if not stays on checkout page
@app.route("/checkout", methods=["GET","POST"])
def checkout():
    new_session()
    basket_count = basket_total()
    cardform = CardForm()
    if cardform.validate_on_submit():
        return redirect(url_for("success"))
    return render_template("checkout.html", cardform=cardform, basket_count=basket_count)

#empties basket and shows successful checkout
@app.route("/success")
def success():
    session["basket_items"] = []
    return render_template("success.html")

#allows user to register an account, if successful added to database and directed to login page
@app.route("/register", methods=["GET","POST"])
def register():
    new_session()
    basket_count = basket_total()
    form = RegisterForm()
    if form.validate_on_submit():
        User.register(form.username.data, form.password.data)
        return redirect(url_for("login"))
    return render_template("register.html", form=form, basket_count=basket_count)

#login page, checks if username matches password, if yes logs in and directs to home page
@app.route("/login", methods=["GET","POST"])
def login():
    new_session()
    basket_count = basket_total()
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.verify_password(form.password.data):
            return redirect(url_for("login", **request.args))
        login_user(user, form.remember_me.data)
        return redirect(url_for("index"))
    return render_template("login.html", form=form, basket_count=basket_count)

#logs out and returns to home page
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))
    
if __name__ == '__main__':
    app.run(debug=True)
