from fastapi import FastAPI

app = FastAPI()


# Route 1: Test API
@app.get("/test")
def test():
    return {"message": "Hello, FastAPI"}


# Route 2: Greet API (Path parameter)
@app.get("/greet/{name}")
def greet(name: str):
    return {"message": f"Hello, {name}!"}