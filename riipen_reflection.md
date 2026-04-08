# Riipen Project Reflection: Waysights AI Support Assistant & Map Visualizer

## Project Overview
For this project, my goal was to develop an intelligent, specialized AI assistant for Waysights that could not only answer dynamic user queries using internal knowledge bases but also actively retrieve and visualize specific user trip data on a map. By the end of the project, we successfully transitioned a conceptual application into a fully operational architecture merging a responsive Javascript web frontend with a fast, generative AI backend.

---

## 🌟 What Went Well

1. **Successful RAG (Retrieval-Augmented Generation) Integration:** 
   We successfully implemented a ChromaDB vector database to persist knowledge from company PDFs. By actively embedding queries and passing context directly to Google's Gemini Flash model, the chatbot provides grounded, accurate answers without hallucinating unsupported responses. 

2. **Personalized Context without Token Bloat:**
   A major technical success was architecting the dynamic data retrieval system. We refactored the application to target specific sub-sets of a user's CSV data on a per-request basis. This drastically reduced the AI's token-context footprint—resulting in faster execution, cost efficiency, and circumventing `429 Resource Exhausted` rate-limits.

3. **Dynamic Frontend Map Interactivity:**
   Building the Leaflet.js prototype UI from the ground up went exceptionally well. Integrating open-source map dependencies (Nominatim for geocoding and OSRM for dynamic route snapping) effectively transformed flat, text-based LLM outputs into tangible visual map assets that immediately improve the user's navigational experience. 

---

## 📈 What I Learned & Challenges Overcome

1. **Managing Model Deprecation & API Nuances:** 
   One of the largest hurdles was debugging sudden `503 Unavailable` and `404 Not Found` API crashes. I learned the critical importance of keeping tightly coupled dependencies synced, as AI cloud providers (like Google's Gen AI platform) routinely deprecate pre-release models (e.g., `gemini-3-flash-preview` or structural `embedContent` endpoints). I gained deep, practical experience tracking these failures down to their root API calls and swapping in production-ready fallback models.

2. **Geospatial Processing Constraints:**
   When plotting dynamic data directly from text (user addresses), string sanitation and standardizing geographical endpoints became incredibly important. I learned that geocoders can break dynamically if edge-cases (like complex postal codes) are passed sequentially, necessitating resilient JavaScript fallback structures so the application does not break simply if a marker fails to load.

3. **Creating Guardrails for AI Behavior:**
   I refined my understanding of prompt engineering by defining concrete escalation and visualizer trigger behaviors (e.g., making the AI invisibly output `[MAP_ROUTE: exact_route_name]`) to safely drive frontend functions. It taught me how AI pipelines belong not just in generating chat but in reliably routing application state.

## Conclusion
Ultimately, the Waysights project was a phenomenal opportunity to blend data engineering, generative artificial intelligence, and interactive web development. I'm leaving this project with a vastly stronger intuition for how modern LLM pipelines scale and behave in strict production environments.
