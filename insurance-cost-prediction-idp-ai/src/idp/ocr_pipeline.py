from typing import List
import boto3
import json

class OCRPipeline:
    def __init__(self, bucket_name: str):
        self.bucket_name = bucket_name
        self.textract_client = boto3.client('textract')

    def process_document(self, document_name: str) -> dict:
        response = self.textract_client.analyze_document(
            Document={'S3Object': {'Bucket': self.bucket_name, 'Name': document_name}},
            FeatureTypes=['TABLES', 'FORMS']
        )
        return response

    def extract_text(self, response: dict) -> List[str]:
        text_blocks = []
        for item in response['Blocks']:
            if item['BlockType'] == 'LINE':
                text_blocks.append(item['Text'])
        return text_blocks

    def extract_tables(self, response: dict) -> List[List[str]]:
        tables = []
        for item in response['Blocks']:
            if item['BlockType'] == 'TABLE':
                table = []
                for relationship in item.get('Relationships', []):
                    if relationship['Type'] == 'CHILD':
                        for child_id in relationship['Ids']:
                            child_block = next(b for b in response['Blocks'] if b['Id'] == child_id)
                            if child_block['BlockType'] == 'CELL':
                                cell_text = self.extract_cell_text(response, child_block)
                                table.append(cell_text)
                tables.append(table)
        return tables

    def extract_cell_text(self, response: dict, cell_block: dict) -> str:
        cell_text = []
        for relationship in cell_block.get('Relationships', []):
            if relationship['Type'] == 'CHILD':
                for child_id in relationship['Ids']:
                    child_block = next(b for b in response['Blocks'] if b['Id'] == child_id)
                    if child_block['BlockType'] == 'WORD':
                        cell_text.append(child_block['Text'])
        return ' '.join(cell_text)

    def run_pipeline(self, document_name: str) -> dict:
        response = self.process_document(document_name)
        extracted_text = self.extract_text(response)
        extracted_tables = self.extract_tables(response)
        return {
            'text': extracted_text,
            'tables': extracted_tables
        }