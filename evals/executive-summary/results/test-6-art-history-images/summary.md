This PLOS ONE paper introduces the Materials in Paintings (MIP) dataset, 19,325 museum paintings annotated with where materials such as fabric, skin, and stone appear. The authors use it to study how painters depict materials and what that reveals about human perception, art history, and computer vision.

**Key takeaways**

1. **Large material-labelled art set**: Nine open-access galleries supplied the paintings, and people drew 227,810 bounding boxes across 15 coarse materials and over 50 fine-grained types.
2. **Painted highlights follow a recipe**: Painters put highlights on drinking glasses in a stylized window shape. Annotators agreed more on painted highlights (0.33) than on photo highlights (0.21).
   <img src="https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g004" alt="Overlaid highlights on glasses, split by photo and painting and by glass shape" width="480">
3. **Stable material mix**: Skin and fabric are the most common materials, and their share barely shifts across centuries.
4. **Painting-trained classifiers generalize better**: A fabric classifier trained on paintings scored 57.8% on photos, while the photo-trained one scored 49.5% on paintings. People often preferred the cues its heatmaps showed.
   <img src="https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g014" alt="How often humans preferred each classifier's cues, by material and domain" width="480">
5. **Clicks yield good outlines**: Four extreme clicks plus a fine-tuned DEXTR model reached 78.4% mean IOU against human segments, showing a photo-trained tool transfers to paintings.
6. **Auto-detection is rough**: Detected boxes were judged accurate 55% of the time, which is usable but not yet reliable.
