A python based AI travel planner app that takes an input of a destination and plans a trip itenerary.
The source address/location will always be the user's predefined location (lat, long).
the destination location will be read and find its coordinates (lat, long). then calculates the distance between the two places and time taken for travel. these values can be obtained from an open ource map API. for the initial stage, a mock function which returns a random value can be implemented.
Based on the distance, it calculates the fuel consumption averaging at 14 kmpl. and fuel price of Rs.107
Assuming two people, it calculates the food expenses and hotel stay. Initially, food - Rs.150 per person per meal. and hotel at Rs. 2000 per day for 2 bed. (todo: later develop actual ones to find actual restaurants or hotels)
Search web on the destination location and find scenic places to visit, activities to do, time spend ususally.
Based on all the above details, prepare an itenerary. start time, expected arrival, activities, suggested no. of days of stay, return time expected, total budget etc. (todo: later add suggestion on driving based on road conditions like to avoid driving during night through an area or something)
Use llama.cpp or ollama as AI endpoint for generating the itenerary.