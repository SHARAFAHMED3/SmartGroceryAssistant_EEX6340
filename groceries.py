import json
from datetime import datetime, timedelta
import google.generativeai as genai
import os

# Configure Gemini API
# Using the key provided by the user
genai.configure(api_key="AIzaSyC7LMPh4x32EwAuK22F9qBNPyTGzATxyaM")
MODEL_NAME = 'gemini-2.5-flash'
model = genai.GenerativeModel(MODEL_NAME)

DATA_FILE = "data/grocery_data.json"

class GroceryManager:
    def __init__(self):
        self.data_file = DATA_FILE
        self.load_data()

    def load_data(self):
        if not os.path.exists(self.data_file):
            self.groceries = []
            self.purchase_history = []
            return

        with open(self.data_file) as f:
            data = json.load(f)
            self.groceries = data.get("groceries", [])
            self.purchase_history = data.get("purchase_history", [])

    def save_data(self):
        data = {
            "groceries": self.groceries,
            "purchase_history": self.purchase_history
        }
        with open(self.data_file, 'w') as f:
            json.dump(data, f, indent=2)

    def find_item(self, name):
        for item in self.groceries:
            if item["name"].lower() == name.lower():
                return item
        return None

    def get_ai_suggestions(self, item_name):
        """Uses Gemini API to get a healthier alternative and health info."""
        print(f"🤖 Asking AI ({MODEL_NAME}) for suggestions for '{item_name}'...")
        try:
            prompt = f"For the grocery item '{item_name}', suggest one healthier alternative food item and provide a very short one-sentence health benefit of the alternative. Format: Alternative|Benefit"
            response = model.generate_content(prompt)
            text = response.text.strip()
            if "|" in text:
                alternative, benefit = text.split("|", 1)
                return alternative.strip(), benefit.strip()
            return text, "No specific health info available."
        except Exception as e:
            print(f"⚠️ AI Error: {e}")
            return None, None

    def add_item(self, name, expiry_date, check_expiry=False):
        # Check if exists
        if self.find_item(name):
            return False, "Item already exists."

        # Get AI suggestions
        alternative, health_info = self.get_ai_suggestions(name)

        new_item = {
            "name": name,
            "expiry": expiry_date,
            "alternative": alternative,
            "health_info": health_info,
            "check_expiry": check_expiry
        }
        self.groceries.append(new_item)

        # Update purchase history
        today_str = datetime.today().strftime("%Y-%m-%d")
        self.purchase_history.append({"name": name, "last_bought": today_str})

        self.save_data()
        return True, "Item added successfully."

    def delete_item(self, name):
        self.groceries = [item for item in self.groceries if item["name"] != name]
        self.save_data()

    def get_expiring_items(self):
        today = datetime.today()
        expiring = []
        for item in self.groceries:
            try:
                expiry_date = datetime.strptime(item["expiry"], "%Y-%m-%d")
                days_left = (expiry_date - today).days
                if 0 <= days_left <= 7:
                    item_copy = item.copy()
                    item_copy['days_left'] = days_left
                    expiring.append(item_copy)
            except ValueError:
                continue
        return expiring

    def get_restock_predictions(self):
        today = datetime.today()
        predictions = []
        # Simple logic: suggest if bought > 7 days ago and not currently in list
        current_names = [i['name'].lower() for i in self.groceries]
        
        for item in self.purchase_history:
            try:
                last_bought = datetime.strptime(item["last_bought"], "%Y-%m-%d")
                days_since = (today - last_bought).days
                if days_since >= 7 and item['name'].lower() not in current_names:
                    predictions.append({
                        "name": item['name'],
                        "days_since": days_since
                    })
            except ValueError:
                continue
        # Remove duplicates
        unique_predictions = []
        seen = set()
        for p in predictions:
            if p['name'] not in seen:
                unique_predictions.append(p)
                seen.add(p['name'])
        return unique_predictions

    def get_frequency_predictions(self):
        """Returns items bought frequently (>2 times) that are not in the current list."""
        today = datetime.today()
        purchase_counts = {}
        
        # Count purchases
        for item in self.purchase_history:
            name = item['name'].lower()
            purchase_counts[name] = purchase_counts.get(name, 0) + 1
            
        current_names = [i['name'].lower() for i in self.groceries]
        predictions = []
        
        for name, count in purchase_counts.items():
            # If bought more than twice and not currently in list
            if count > 2 and name not in current_names:
                # Find original casing from history
                original_name = name.capitalize() # Default
                for item in self.purchase_history:
                    if item['name'].lower() == name:
                        original_name = item['name']
                        break
                
                predictions.append({
                    "name": original_name,
                    "count": count,
                    "reason": "Frequent Purchase"
                })
                
        return predictions

# For testing
if __name__ == "__main__":
    manager = GroceryManager()
    print("Groceries:", len(manager.groceries))
    print("Expiring:", manager.get_expiring_items())

