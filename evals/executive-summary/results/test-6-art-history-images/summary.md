This 2021 *PLOS ONE* paper introduces the Materials in Paintings (MIP) dataset, a collection of painted depictions of materials such as fabric, stone, and skin. Material depiction in art has received little attention, so the authors built the dataset from 19,325 paintings in nine open-access galleries, with 227,810 human-drawn bounding boxes and 94k more detected automatically. They use it across perception, art history, and computer vision, finding that painters rely on stylized cues and that classifiers trained on paintings generalize better.

**Key takeaways**

1. **Stylized glass highlights**: Painters placed highlights on drinking glasses in a consistent window shape, and annotator agreement was 0.33 for paintings versus 0.21 for photos.

   <p align="center"><img src="https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g004" alt="Overlaid glass highlights by media and glass shape; painted glasses show clear placement patterns" width="480"></p>

2. **Better generalization**: A classifier trained on paintings scored 57.8% mean F1 on photos, while a photo-trained classifier scored 49.5% on paintings, suggesting paintings teach more robust features.

3. **Human-preferred cues**: Shown the regions each classifier relied on, people chose the painting-trained classifier's cues in 73.2% of cotton/wool cases.

   <p align="center"><img src="https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g014" alt="Human preference for classification cues by classifier and domain" width="480"></p>

4. **Skin and fabric co-occur**: Skin and fabric are the most frequent materials, and paintings average 5.7 materials each. If skin is depicted, fabric appears 94% of the time.

5. **Light from the top-left**: Window-glass heatmaps cluster in the top-left corner, matching the convention that light enters from a top-left window, so painters place materials with lighting in mind.

6. **Imperfect automatic boxes**: Human raters judged automatic boxes at a mean accuracy of 0.55, which the authors expect fine-tuning could improve, though they did not test that.
