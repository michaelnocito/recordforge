"""Word lists for the customer and contact lists. Everything is invented."""

# City, state, ZIP, area code. Real places, so the parts agree with each other.
PLACES: list[tuple[str, str, str, str]] = [
    ("Trenton", "NJ", "08608", "609"), ("Camden", "NJ", "08102", "856"),
    ("Newark", "NJ", "07102", "973"), ("Hartford", "CT", "06103", "860"),
    ("Boston", "MA", "02108", "617"), ("Worcester", "MA", "01608", "508"),
    ("Providence", "RI", "02903", "401"), ("Portland", "ME", "04101", "207"),
    ("Burlington", "VT", "05401", "802"), ("Manchester", "NH", "03101", "603"),
    ("Philadelphia", "PA", "19103", "215"), ("Pittsburgh", "PA", "15222", "412"),
    ("Baltimore", "MD", "21202", "410"), ("Richmond", "VA", "23219", "804"),
    ("Raleigh", "NC", "27601", "919"), ("Atlanta", "GA", "30303", "404"),
    ("Tampa", "FL", "33602", "813"), ("Nashville", "TN", "37203", "615"),
    ("Columbus", "OH", "43215", "614"), ("Chicago", "IL", "60601", "312"),
    ("Milwaukee", "WI", "53202", "414"), ("St. Louis", "MO", "63101", "314"),
    ("Austin", "TX", "78701", "512"), ("Denver", "CO", "80202", "303"),
    ("Phoenix", "AZ", "85004", "602"), ("Boise", "ID", "83702", "208"),
    ("Seattle", "WA", "98101", "206"), ("Sacramento", "CA", "95814", "916"),
]

STATE_NAMES: dict[str, str] = {
    "NJ": "New Jersey", "CT": "Connecticut", "MA": "Massachusetts", "RI": "Rhode Island",
    "ME": "Maine", "VT": "Vermont", "NH": "New Hampshire", "PA": "Pennsylvania",
    "MD": "Maryland", "VA": "Virginia", "NC": "North Carolina", "GA": "Georgia",
    "FL": "Florida", "TN": "Tennessee", "OH": "Ohio", "IL": "Illinois", "WI": "Wisconsin",
    "MO": "Missouri", "TX": "Texas", "CO": "Colorado", "AZ": "Arizona", "ID": "Idaho",
    "WA": "Washington", "CA": "California",
}

COMPANY_NAMES: list[str] = [
    "Bramblecote", "Tallowmere", "Quillstone", "Fennimark", "Oxbarrow", "Larkendale",
    "Pinderfield", "Mosswick", "Corvane", "Thistlebrook", "Hollinset", "Wexmoor",
    "Marrowgate", "Ambercliff", "Ravensholt", "Dunmarrow", "Kestrelby", "Silverfen",
    "Brackenhurst", "Osterlund", "Copperlea", "Windlestone", "Harrowick", "Eastmere",
    "Juniper & Vale", "Stone & Alder", "Finch & Mallow", "Peña & Rowe", "Müller Crest",
    "Barley & Quince",
]

# Industry -> words that finish a company name.
TRADES: dict[str, list[str]] = {
    "Manufacturing": ["Tool Works", "Metal Products", "Packaging"],
    "Healthcare": ["Dental Group", "Family Clinic", "Medical Supply"],
    "Construction": ["Builders", "Roofing", "Electrical"],
    "Food & Beverage": ["Foods", "Bakery Supply", "Coffee Roasters"],
    "Retail": ["Home Goods", "Outfitters", "Garden Centers"],
    "Logistics": ["Freight", "Warehousing", "Courier"],
    "Professional Services": ["Accounting", "Law Offices", "Insurance"],
    "Technology": ["Software", "Networks", "Data Services"],
}

SUFFIXES: list[str] = ["LLC", "Inc.", "Corp.", "Co.", "Ltd."]

FIRST_NAMES: list[str] = [
    "Ana", "Robert", "Priya", "William", "José", "Katherine", "Michael", "Zoë", "James",
    "Fatima", "Elizabeth", "Kenji", "Margaret", "Thomas", "Renée", "Jennifer", "Marcus",
    "Aiko", "Daniel", "Patricia", "Rafael", "Susan", "Christopher", "Amara", "Joseph",
    "Deborah", "Samuel", "Nadia", "Andrew", "Rebecca", "Omar", "Victoria", "Edward",
    "Leila", "Matthew", "Grace", "Benjamin", "Ingrid", "Anthony", "Mei",
]

NICKNAMES: dict[str, str] = {
    "Robert": "Bob", "William": "Bill", "Katherine": "Kathy", "Michael": "Mike", "James": "Jim",
    "Elizabeth": "Liz", "Margaret": "Peggy", "Thomas": "Tom", "Jennifer": "Jen", "Daniel": "Dan",
    "Patricia": "Pat", "Susan": "Sue", "Christopher": "Chris", "Joseph": "Joe", "Deborah": "Deb",
    "Samuel": "Sam", "Andrew": "Andy", "Rebecca": "Becky", "Victoria": "Vicky", "Edward": "Ed",
    "Matthew": "Matt", "Benjamin": "Ben", "Anthony": "Tony",
}

LAST_NAMES: list[str] = [
    "Cruz", "O'Brien", "Muñoz", "Patel", "Nguyen", "Thompson", "García", "Kowalski", "Reed",
    "Okafor", "Van Dyke", "Smith-Jones", "Haddad", "Bennett", "Larsen", "Pérez", "Tanaka",
    "Coleman", "Rossi", "McAllister", "Jensen", "Abbott", "Silva", "Whitfield", "Ortiz",
    "Schäfer", "Dunn", "Ibrahim", "Fletcher", "Moreau", "Castillo", "Yamada", "Boyd",
    "Novak", "Hughes", "Delgado", "Freeman", "Lindqvist", "Parker", "Desai",
]

JOB_TITLES: dict[str, tuple[str, ...]] = {
    "Office Manager": ("Office Mgr", "OFFICE MANAGER", "office manager"),
    "Purchasing Manager": ("Purchasing Mgr", "Purch. Manager", "Purchasing"),
    "Operations Director": ("Dir. of Operations", "Director, Operations", "Ops Director"),
    "Owner": ("OWNER", "Owner/President", "owner"),
    "Accounts Payable Lead": ("AP Lead", "Accts Payable", "A/P Lead"),
    "Vice President of Sales": ("VP Sales", "VP, Sales", "V.P. Sales"),
    "IT Manager": ("IT Mgr", "I.T. Manager", "Manager, IT"),
    "Project Coordinator": ("Project Coord.", "Proj Coordinator", "project coordinator"),
}

REPS: dict[str, tuple[str, ...]] = {
    "Dana Reyes": ("Dana", "D. Reyes", "dreyes"),
    "Tom Whitaker": ("Tom", "T. Whitaker", "twhitaker"),
    "Mei Chen": ("Mei", "M. Chen", "mchen"),
    "Andre Boyd": ("Andre", "A. Boyd", "aboyd"),
}

LEAD_SOURCES: dict[str, tuple[str, ...]] = {
    "Website": ("web", "Web Site", "website form", "WEBSITE"),
    "Referral": ("referal", "Word of mouth", "Ref", "referred by client"),
    "Trade Show": ("tradeshow", "Trade show 2024", "expo booth", "Event"),
    "Cold Call": ("cold-call", "phone out", "COLD CALL"),
    "Email Campaign": ("E-mail", "email blast", "Newsletter"),
    "Partner": ("partner ref", "PARTNER", "Reseller"),
}

STAGES: dict[str, tuple[str, ...]] = {
    "Lead": ("lead", "New lead", "LEAD"),
    "Marketing Qualified Lead": ("MQL", "Mktg Qualified", "mql"),
    "Sales Qualified Lead": ("SQL", "Sales Qual.", "sql"),
    "Customer": ("customer", "Client", "CUST", "Active customer"),
    "Former Customer": ("Ex-customer", "Inactive", "former client"),
}

DEAL_STAGES: dict[str, tuple[str, ...]] = {
    "Qualified": ("qualified", "Qual", "1 - Qualified"),
    "Proposal Sent": ("Proposal", "proposal sent", "2 - Proposal", "Quote sent"),
    "Negotiation": ("Negotiating", "NEGOTIATION", "3 - Negotiation"),
    "Closed Won": ("Won", "closed-won", "WON!!", "Closed/Won"),
    "Closed Lost": ("Lost", "closed-lost", "LOST", "Closed/Lost"),
}

OPT_IN: dict[str, tuple[str, ...]] = {
    "Yes": ("Y", "yes", "TRUE", "x"), "No": ("N", "no", "FALSE", "DO NOT EMAIL"),
}

SERVICES: list[str] = [
    "Annual software plan", "Setup and training", "Data import", "Support plan",
    "Extra user seats", "Custom reports", "On-site visit", "System review",
]
