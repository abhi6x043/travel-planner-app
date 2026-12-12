# AI Travel Planner Implementation Plan

## 1. Technology Stack

*   **Language:** Python 3.x
*   **Core Libraries:**
    *   `requests`: For interacting with external APIs (Map API, AI endpoint).
    *   `geopy` or similar: For geographical calculations (distance, time).
    *   `BeautifulSoup` or `requests-html`: For web scraping (finding scenic spots).
    *   `ollama` or `llama-cpp-python`: For interfacing with the local LLM endpoint.
*   **Structure:** Modular design adhering to clean Python standards.

## 2. Modules

1.  **`location_service.py`**: Handles all geocoding tasks.
    *   *Functionality:* Get user location, fetch destination coordinates (using Map API), calculate distance and travel time.
2.  **`finance_calculator.py`**: Manages all cost estimations.
    *   *Functionality:* Calculate fuel costs, food expenses, and hotel costs based on distance and duration.
3.  **`destination_enricher.py`**: Responsible for external data gathering.
    *   *Functionality:* Search web for attractions, activities, and typical visit times for the destination.
4.  **`ai_planner.py`**: Handles the interaction with the LLM.
    *   *Functionality:* Constructs the prompt, sends context data to the AI endpoint, and parses the generated itinerary.
5.  **`main.py`**: Orchestrates the workflow.
    *   *Functionality:* Takes user input, calls modules sequentially, aggregates results, and prints the final itinerary.

## 3. Data Sources and APIs

*   **Map API (Distance/Time):**
    *   *Initial Stage (Mock):* A function in `location_service.py` that returns random distance/time values.
    *   *Future (Real):* Integration with a service like Google Maps Distance Matrix API or OpenStreetMaps API.
*   **Web Search (Attractions):**
    *   *Initial Stage (Mock):* A function in `destination_enricher.py` that returns hardcoded lists of attractions.
    *   *Future (Real):* Scraping or using a dedicated search API for destination data.
*   **AI Endpoint (Itinerary Generation):**
    *   *Initial Stage (Mock):* Direct call to a local `ollama` or `llama.cpp` endpoint.
    *   *Future (Real):* Secure connection setup for a hosted LLM service.

## 4. Implementation Steps

1.  **Setup:** Initialize project structure and install dependencies.
2.  **Location:** Implement `location_service.py` with mock distance/time functions.
3.  **Finance:** Implement `finance_calculator.py` with hardcoded initial costs.
4.  **Enrichment:** Implement `destination_enricher.py` with mock data gathering.
5.  **AI Integration:** Implement `ai_planner.py` to structure the complex prompt.
6.  **Orchestration:** Implement `main.py` to run the full pipeline.
7.  **Refinement:** Iterate on prompt engineering and integrate real APIs in subsequent phases.