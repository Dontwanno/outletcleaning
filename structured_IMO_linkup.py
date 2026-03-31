from linkup import LinkupClient

client = LinkupClient(api_key="2c63600c-a6d9-453f-b1a8-ac3a88146952")

# Use a raw string (r"") to make it easier to handle quotes
json_schema = r"""
{
  "type": "object",
  "properties": {
    "IMO": {
      "description": "Vessel IMO number",
      "type": "string"
    }
  },
  "required": ["IMO"]
}
"""

response = client.search(
  query="ODYSSEY OF THE SEAS : OY-0132",
  depth="standard",
  output_type="structured",
  include_images=False,
  structured_output_schema=json_schema,
    include_domains=["https://www.marinetraffic.com"],
  include_sources=False,
)

print(response)