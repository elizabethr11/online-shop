from products import app, db, Products

#product information to add to database
product_list = [
    { "name": "Retrovision (Honey Revenge)", "price": 999, "description": "Honey Revenge's 2023 debut album", "filename": "retrovision", "impact":"1.72", "extract":"Rerun - Honey Revenge"},
    { "name": "F.E.A.R (Stand Atlantic)", "price": 1199, "description": "Stand Atlantic's 2022 3rd album", "filename": "fear", "impact":"3.44", "extract":"van gogh - Stand Atlantic"},
    { "name": "A Call To The Void (Hot Milk)", "price": 1199, "description": "Hot Milk's 2023 debut album", "filename": "void", "impact":"0.04", "extract":"BLOODSTREAM - Hot Milk"},
    { "name": "Mutation (RedHook)", "price": 899, "description": "RedHook's 2024 2nd album", "filename": "mutation", "impact":"3.44", "extract":"Dr. Frankenstein - RedHook"},
    ]

#creating database
with app.app_context():
    db.create_all() 
    for product in product_list:
        newProduct = Products(name=product["name"], price=product["price"], description=product["description"], filename=product["filename"], impact=product["impact"], extract=product["extract"])
        db.session.add(newProduct)  
    db.session.commit()


