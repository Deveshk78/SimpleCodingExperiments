import boto3
import oracledb
import psycopg2
from langchain_aws import BedrockEmbeddings, ChatBedrock
from langchain_community.vectorstores import Redis
from langchain_experimental.text_splitter import SemanticChunker
from langchain_huggingface import HuggingFacePipeline
from langchain_core.documents import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

# 1. Configuration & Clients
REDIS_URL = "redis://localhost:6379"
INDEX_NAME = "multi_source_library"
embeddings = BedrockEmbeddings(model_id="amazon.titan-embed-text-v1")

# 2. Unified Data Fetching Function
def fetch_all_data():
    all_docs = []
    
    # A. Fetch from Oracle
    # Example using a standard connection; customize your query
    conn_ora = oracledb.connect(user="user", password="pwd", dsn="localhost:1521/xe")
    with conn_ora.cursor() as cur:
        cur.execute("SELECT book_content FROM library_table")
        for row in cur.fetchall():
            all_docs.append(Document(page_content=row[0], metadata={"source": "oracle"}))
    
    # B. Fetch from DynamoDB
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    table = dynamodb.Table('Books')
    response = table.scan()
    for item in response.get('Items', []):
        all_docs.append(Document(page_content=item['content'], metadata={"source": "dynamo"}))
        
    # C. Fetch from PostgreSQL
    conn_pg = psycopg2.connect("dbname=lib user=user password=pwd host=localhost")
    with conn_pg.cursor() as cur:
        cur.execute("SELECT content FROM books_table")
        for row in cur.fetchall():
            all_docs.append(Document(page_content=row[0], metadata={"source": "postgres"}))
            
    return all_docs

# 3. Pipeline Execution (The Flow)
# Fetch, Chunk, and Index
raw_documents = fetch_all_data()

# Semantic Chunking: Analyzes content to find logical breakpoints
semantic_splitter = SemanticChunker(embeddings)
chunks = semantic_splitter.split_documents(raw_documents)

# Indexing in Redis
vectorstore = Redis.from_documents(chunks, embeddings, redis_url=REDIS_URL, index_name=INDEX_NAME)

# 4. Orchestration
llm = ChatBedrock(model_id="anthropic.claude-3-sonnet-20240229-v1:0")

prompt_template = """Answer based on the library context: {context}
Question: {question}
Answer:"""
PROMPT = PromptTemplate(template=prompt_template, input_variables=["context", "question"])

qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    chain_type="stuff",
    retriever=vectorstore.as_retriever(),
    chain_type_kwargs={"prompt": PROMPT}
)

# 5. Execute
print(qa_chain.invoke({"query": "List all math books found across all library databases."}))