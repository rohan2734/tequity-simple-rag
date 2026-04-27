Build a FastAPI service called docqa with two endpoints:

POST /ingest accepts a list of text documents (id + content), chunks them, embeds them, and stores them in an in-memory vector store. No external vector DB, just numpy or a dict.
POST /query accepts a question, retrieves the top-k relevant chunks, calls an LLM (use the Anthropic or OpenAI SDK, key provided), and returns an answer with the chunk IDs cited.

Requirements:

Chunking must be configurable (size and overlap)
/query must return citations, every claim should be traceable to a chunk ID
Handle the case where the LLM call fails or times out, return a useful error not a 500
Add basic logging that captures: query, retrieved chunk IDs, latency, token count
Write at least one integration test that runs end-to-end with a mocked LLM

You have 50 minutes. Use any AI coding agent. Talk through your decisions.