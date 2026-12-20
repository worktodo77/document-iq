"""Pictures in the matter folder, and their model-written descriptions (D-84 to D-88, A-28).

``collect`` finds every picture worth describing and says where it sits;
``describe`` runs the local vision model over them; ``write`` emits
``image_descriptions.csv``. Every description is a FINDING AID, never evidence:
it is not written into ``clean_text/``, it sits outside the byte-identical
claim (D-86), and a keyword hit sends the reader to the page to cite.
"""
