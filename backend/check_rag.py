from app.rag.retriever import retrieve_nutrition_context, get_collection_count
print('RAG docs:', get_collection_count())
results = retrieve_nutrition_context('protein in paneer and dal for vegetarians', n_results=3)
for r in results:
    src = r['source']
    text = r['text'][:100]
    print(f'  [{src}] {text}...')
