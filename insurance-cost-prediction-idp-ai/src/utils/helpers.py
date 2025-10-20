def load_json(file_path):
    import json
    with open(file_path, 'r') as file:
        return json.load(file)

def save_json(data, file_path):
    import json
    with open(file_path, 'w') as file:
        json.dump(data, file, indent=4)

def calculate_percentage(part, whole):
    return 100 * float(part)/float(whole)

def format_currency(value):
    return "${:,.2f}".format(value)

def log_message(message):
    import logging
    logging.basicConfig(level=logging.INFO)
    logging.info(message)