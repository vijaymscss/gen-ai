
TEST_DATASET = [
    {
        "id": "Q001",
        "question": "Which schemes provide subsidies for paddy farmers?",
        "expected_answer": (
            "The TNAU source describes subsidy-related schemes including "
            "the Assistance to the farmers for quality seed production, "
            "Cereals Development Programme - Paddy, IAMWARM and "
            "Seed Village Scheme."
        )
    },
    {
        "id": "Q002",
        "question": "What is the subsidy under Cereals Development Programme?",
        "expected_answer": (
            "The source describes a subsidy of Rs.5 per kg of paddy seeds, "
            "or 50% of the cost, whichever is less."
        )
    },
    {
        "id": "Q003",
        "question": "Who is eligible for the Seed Village Scheme?",
        "expected_answer": (
            "The graph data describes eligibility as all farmers willing "
            "to produce quality seeds."
        )
    },
    {
        "id": "Q004",
        "question": "Which schemes support paddy cultivation?",
        "expected_answer": (
            "Examples include Assistance to the farmers for quality seed "
            "production, Cereals Development Programme - Paddy, "
            "Integrated Pest Management Demonstration cum Training, "
            "IAMWARM and Seed Village Scheme."
        )
    },
    {
        "id": "Q005",
        "question": "Which department manages these agricultural schemes?",
        "expected_answer": (
            "The graph data identifies the Department of Agriculture, "
            "Tamil Nadu as the managing department."
        )
    },
    {
        "id": "Q006",
        "question": "What benefits are provided under IAMWARM?",
        "expected_answer": (
            "The graph data describes a 100% subsidy or Rs.6,000 "
            "for eligible farmers through a Water Users' Association."
        )
    },
    {
        "id": "Q007",
        "question": "What is the eligibility for quality seed production assistance?",
        "expected_answer": (
            "Farmers who produce and supply seeds to the Department "
            "of Agriculture on a contract basis are eligible."
        )
    },
    {
        "id": "Q008",
        "question": "What support is provided under Integrated Pest Management Demonstration cum Training?",
        "expected_answer": (
            "The graph data describes training and support, "
            "with 30 farmers per training."
        )
    },
    {
        "id": "Q009",
        "question": "Does the Cereals Development Programme provide benefits to SC/ST farmers?",
        "expected_answer": (
            "Yes. The source states that preference is given to "
            "Small and Marginal women farmers and that 30% flow "
            "is assured to SC/ST."
        )
    },
    {
        "id": "Q010",
        "question": "What is the minimum support price for paddy?",
        "expected_answer": (
            "The scraped source contains historical paddy MSP figures "
            "for 2010-11: Rs.1,000 for Common variety and Rs.1,030 "
            "for Grade A. These should not be treated as current prices."
        )
    }
]


SEARCH_MODES = [
    "traditional",
    "graph",
    "combined"
]
