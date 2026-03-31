from linkup import LinkupClient

client = LinkupClient(api_key="2c63600c-a6d9-453f-b1a8-ac3a88146952")

response = client.search(
  query="",
  depth="standard",
  output_type="sourcedAnswer",
  include_images=False,
  include_inline_citations=False,
)

# Do regex search for the IMO number and then pick the most often occurring one as the most likely correct one. 
# Then do a final search for that IMO number to confirm it is correct and get the vessel name to do a final check against the outlet name.

IMO_regex = r"(?:^|[^\d])(\d{7})(?:[^\d]|$)"