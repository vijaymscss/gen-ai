from langchain_core.documents import Document


def convert_to_documents(mobiles: list[dict]) -> list[Document]:
    documents = []

    for mobile in mobiles:
        processor = mobile.get("processor") or {}
        storage = mobile.get("storageDetails") or {}

        content = f"""
Brand: {mobile.get('brand', 'Not specified')}
Model: {mobile.get('model', 'Not specified')}
Price: {mobile.get('price', 'Not specified')}
Released Year: {mobile.get('releasedYear', 'Not specified')}
Processor: {processor.get('name', 'Not specified')}
Processor Cores: {processor.get('cores', 'Not specified')}
RAM: {mobile.get('ram', 'Not specified')}
Storage: {storage.get('capacity', 'Not specified')}
Storage Type: {storage.get('type', 'Not specified')}
Camera: {mobile.get('camera', 'Not specified')}
Display: {mobile.get('display', 'Not specified')}
Battery: {mobile.get('battery', 'Not specified')}
Operating System: {mobile.get('operatingSystem', 'Not specified')}
Connectivity: {mobile.get('connectivity', 'Not specified')}
Water Resistance: {mobile.get('waterResistance', 'Not specified')}
""".strip()

        metadata = {
            "brand": str(mobile.get("brand") or ""),
            "model": str(mobile.get("model") or ""),
            "price": mobile.get("price"),
            "releasedYear": mobile.get("releasedYear"),
            "ram": str(mobile.get("ram") or ""),
            "storage": str(storage.get("capacity") or ""),
            "processor": str(processor.get("name") or ""),
        }

        documents.append(Document(page_content=content, metadata=metadata))

    print(f"Converted {len(documents)} records into Documents")
    return documents
