# Materials In Paintings (MIP): An interdisciplinary dataset for perception, art history, and computer vision

By Van Zuijlen, Lin, Bala, Pont and Wijntjes, *PLOS ONE*, 2021.

## Abstract

The authors built a dataset of how painters depict materials: 19,000 paintings with more than 200,000 bounding boxes, rectangles drawn around a material in an image, from which outlines were extracted automatically. Every box has a coarse label such as fabric, and half also have a fine label such as velvety or silky. The data can be browsed and downloaded at [materialsinpaintings.tudelft.nl](https://materialsinpaintings.tudelft.nl/). The paper shows its use in three fields: painters convince viewers with stylized shortcuts, materials follow strong patterns in where and how often they appear, and computer programs trained on paintings learn sturdier, more human-like visual cues that can even reveal hidden cues of perception.

## Introduction

Painters, unlike photographers, are not bound to optical projection, so they can freely change the flat image features of a picture. Their aim is not physical correctness but an image that works for a human viewer; rather than copying what the eye receives, they may adjust stock templates until the result "fits" perception. That makes paintings poor samples of the real world, but, as the psychologist James Gibson, known for studying how we perceive our surroundings, acknowledged, they are the product of endless visual experimenting and so essential for studying vision. Research has looked far more at how paintings show space than how they show materials. People recognize materials quickly and accurately in both photos and paintings and can see properties such as gloss, softness and transparency, and a single material like fabric varies enormously. The authors call the whole history of art the largest perceptual experiment ever run.

### A simple taxonomy of image datasets

Studying materials in art needs a dataset linking artworks to material perception, so the authors introduce the Materials in Paintings (MIP) dataset. They sort image datasets into three uses, perceptual, ecological and computer vision, and place MIP within each before describing how it was built and running small experiments for every use.

#### Perceptual datasets

Perception researchers show people images, called stimuli, and relate what they perceive to what the image contains. Stimuli come in three kinds. Natural stimuli are ordinary photos, used for example to study which pictures or faces are memorable or how novel objects are classified. Synthetic stimuli are made artificially, as renderings, drawings or paintings; their image statistics, such as the spread of brightness and contrast, often differ from real scenes, and paintings have been used to study emotion and beauty while tested how memorable data charts are. Manipulated stimuli are altered versions of either kind, where the change is the variable being tested: one database holds scenes with deliberate inconsistencies, and another found that scrambled-texture versions of animals showed perceived size depends on mid-level image statistics.

Manipulated and synthetic images have an advantage: judgments can be compared with a known variable. Paintings are a special case, since they are synthetic images made with oils and pigments yet also flat objects, and the real scene behind them usually cannot be measured. But how the painter built the illusion can often be seen or inferred, or found by chemical analysis. In, a professional painter rebuilt a convincing bunch of grapes layer by layer from a 17th-century recipe, each layer adding one cue that helps the eye read grapes. Paintings have physical limits, such as a narrower range of brightness than real scenes, which may push painters toward different strategies, yet materials and their properties are perceived in paintings much as in photos. The authors study only the image, so "paintings" here means images of paintings.

Over centuries painters found perceptual shortcuts, stylized depictions that reliably trigger a perception, and the steps to produce one form a perception-based recipe. Studying these shortcuts and the cues they supply can reveal how vision works, which the authors demonstrate with highlights in paintings and photos.

#### Ecological datasets

To understand vision one must also know what input the environment supplies. This visual ecology splits into natural ecology, the physical world, and cultural ecology. Examples from natural ecology include hyperspectral images, which record many more color bands than a camera, used to study metamers (colors that look identical but come from different light spectra) and changes in lighting; calibrated images used to study color constancy, our ability to see an object's true color under colored light; the SYNS database, which links image statistics to physical ones; and photos from Botswana thought to resemble the setting of early humans, used to study how vision evolved. Modern people mostly live in human-built cities, so their visual statistics differ, as a dataset of scene orientations shows.

Paintings reflect natural ecology only loosely, but they strongly represent cultural ecology, having shaped visual conventions down to today's film and photography. Scientists and art historians both study their rules, such as light usually coming from the top left, likely tied to the brain's built-in assumption that light comes from above. Museums have digitized whole collections, often with few copyright limits, and together with better image analysis this has created Digital Art History, the computer study of artworks' style, beauty and shared patterns, including a system that extracts garment colors from portraits to track fashion.

Crowley and Zisserman noted that art historians must find paintings to study by hand. A material dataset could ease that, for instance for stone, or for fabrics and subtypes like velvet, silk and lace when studying clothing by country or artist. Skin is often studied too: the Metropolitan Museum's essay on Renaissance anatomy used only its own works, which MIP could extend to other collections, and food and flora categories could find still lifes and flower pieces. Following the vision scientist Edward Adelson, every "thing" is made of some "stuff", so skin and food count as materials.

#### Computer vision datasets

Most image datasets come from computer vision, the field that teaches computers to understand images. An early large object dataset trained and tested recognition methods, and ImageNet and CIFAR became the standard sets of the last decade of deep learning, computer systems that learn by adjusting many layers of artificial neurons. Material perception has recently drawn more attention: OpenSurfaces has about 70,000 crowd-sourced outlines of materials in photos, and Materials in Context improved on it with 3 million samples across 23 classes. No dataset gives material information for paintings.

Art datasets do exist: WikiArt, run by a non-profit to "make world's art accessible to anyone and anywhere" and widely used in science; Painting-91, about 4,000 paintings by 91 artists, for sorting by style or artist; and Art500k, over 500,000 low-resolution artworks for identifying content and style.

Humans handle painted images easily, but computers suffer from domain shift, a drop in performance when images differ from those they learned on. Paintings differ from photos in composition, texture, color, tone, perspective and style. Photos are quick snapshots with varied composition, while paintings are deliberately composed and follow historical style trends. Humans can tell styles apart, such as Baroque and Impressionism, and judge similarity, and research on style classification and style transfer, programs that redraw a photo in an artist's manner, tries to model this.

Humans can also ignore style, recognizing the same person painted by different artists, and domain adaptation research aims for the same in machines. Style transfer images can help train sturdier networks, but they are not real paintings, lacking paintings' varying style within one image and their conventions of composition.

So learning from paintings directly can matter. A self-driving car can learn from photos and simulations, but general visual intelligence needs many kinds of images, and a system meant to see as humans do could benefit greatly, because paintings are made by and for human perception and contain the cues that trigger it.

#### The multifaceted nature of datasets

These categories overlap. The Flickr Material Database was built to test how fast people recognize materials, yet became a computer vision dataset, even for its creators. Paintings suit all three uses at once, perception experiments, digital art history (cultural ecology) and training computers, and MIP was designed for that.

## Methods

The dataset holds high-quality painting images from international museums, where human annotators boxed 15 material categories, sub-divided into over 50 fine-grained ones, with outlines extracted automatically; all images, boxes, labels and details are online. Workers came from Amazon Mechanical Turk (AMT), a website paying people for small online tasks: 4,451 took part with written consent, under approval from Delft University of Technology's ethics committee and following the Declaration of Helsinki, the international ethics code for research on people. The first two stages come from an earlier study by three of the authors. The authors collected paintings, workers marked which materials each painting showed, then drew boxes around them, and finally gave boxes fine labels.

### Collecting paintings

The authors gathered 19,325 high-quality digital reproductions from 9 open-access online museums, by automated web scraping or an API, a service for requesting data from a site, along with title, estimated year and artist for most. The largest sources were the Rijksmuseum (4,672), the Metropolitan Museum of Art (3,222) and Sweden's Nationalmuseum (3,077). The galleries' year estimates exist for 92% of boxes.

![Fig 1. Histogram of the distribution of paintings over time. Each bin equals 20 years.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g001)

The histogram shows how many paintings fall in each 20-year span.

### Image-level coarse-grained material labels

The authors listed 15 categories: animal, ceramic, fabric, sky, stone, flora, food, gem, wood, skin, glass, ground, liquid, paper and metal, meant to be short yet cover most "stuff" in a painting. It shares 8 categories with one earlier list and 11 with another, renaming "water" to "liquid".

Their idea of material follows Adelson: not just building materials like wood and stone but whatever "stuff" makes up "things". Few would call a banana a material, yet people recognize its banana-material and judge its properties, so food and animal were included. Skin was used instead of a broader "human" category because science is interested in how skin is painted and perceived. Sky and ground are not typical materials but fill much of many paintings, so they were added to cover the canvas more densely.

In each AMT task a worker saw 40 paintings and one material and clicked the paintings showing it, such as wood. Each painting was shown to at least 5 workers per material, and a material counted as present if at least 80% said yes. This stage gathered 1,614,323 responses from 3,233 workers.

### Extreme click bounding boxes

Knowing a material is present says neither how often it appears nor where. So workers made extreme click bounding boxes: they clicked a material's highest, lowest, leftmost and rightmost points, which define a box, making up to 5 per target material.

![Fig 2. An example of four extreme clicks (marked in green) made by a user on a piece of fabric. These points correspond to the most left, most right, highest and lowest points on the annotated item. The red-line displays the resulting bounding box. *Samuel Barber Clark*, by *James Frothingham*, 1810, Cleveland Museum Of Art, image reproduced under a CC0 license.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g002)

The figure shows the four green clicks on a coat and the red box they produce.

The tool let workers zoom, pan and drag points. After about 2,000 boxes from 114 workers, quality varied so much that the task was limited to 10 to 20 hand-picked good workers, checked by the authors, with some dropped and others admitted after paid qualification tests. Workers made 227,810 boxes in total.

#### Automatic bounding boxes

To find materials in paintings outside the dataset, the authors trained FasterRCNN, a widely used neural network that finds and labels objects with boxes. They used a public version built on ResNet-50, a standard 50-layer image network, with a feature pyramid network that helps find things at different sizes, started from a model pre-trained on COCO, a large photo dataset, and trained it for 100 passes through the data with default settings. It learned on 90% of the annotated paintings and was tested on the other 10%. It was then run on all paintings to annotate them more fully. Boxes below 50% confidence were removed, as were those overlapping a human box by at least 50% on intersection over union, a measure of how much two areas coincide, adding 94,000 boxes.

### Fine-grained labels

Next, boxes got fine labels (Table 2): a fabric box could become silk, velvet, fur and so on. Boxes that were too small (width × height in pixels ≤ 5,000) and sky, ground and skin boxes were skipped, leaving 150,693 human-made boxes; automatic boxes got none. Each was judged by at least 5 workers, and a label was assigned at 70% agreement. Workers saw a written description of each category but no example pictures, so they would rely on their own perception instead of matching templates.

Choosing labels that are short, consistent, useful across fields and still recognizable to untrained people proved hard. The authors first split each material into as few labels as would cover every case, such as processed or natural wood. Where a full list grew too long they added "other": glass was mostly windows or containers, with "other" for edge cases like spectacles and glass eyes.

For metal they considered iron, bronze, copper, silver and gold, but feared untrained workers could not tell them apart, and splitting by object, like swords or nails, would make it about objects, not materials. So metal and ceramic were split by color, which often signals what the object is.

Workers saw one box at a time, picked the best label, or chose "not target material". Over a million responses from 1,114 workers gave 105,708 boxes a fine label. The largest coarse categories were skin (32,323), fabric (31,557), metal (27,708) and wood (26,953); among fine labels, trees (12,851), processed wood (12,810) and natural wood (10,751) led, while fur (27) and nuts (8) were rare.

## Results and demonstrations

The authors ran varied experiments to show the dataset's use, starting with basic statistics, then grouping findings by perception, cultural ecology and computer vision.

### Dataset statistics

The final dataset has 19,325 paintings, 227,810 human boxes and 94,000 more detected by FasterRCNN. Every box has a coarse label and 105,708 also have a fine label, counted per category in Table 2. Where and how often materials appear together is covered later.

### Perceptual demonstrations

Parts of the dataset can serve as stimuli in experiments, shown here by a study of painted highlights on drinking glasses.

#### Perception-based recipes in painterly depictions

The authors treat painting techniques as perception-based recipes that produce stylized depictions triggering a robust perception, so their image features can show what cues the visual system needs.

They tested this on glass. Highlights on painted drinking glasses are usually shaped like windows, even outdoors, a habit seen even in today's cartoons, and this window highlight seems to be a reliable cue for the glossiness of glass. Four people annotated: 3 authors and one lab member unaware of the purpose.

The authors used 110 images, half paintings and half photos. From the dataset's glass container boxes they hand-picked drinking glasses, excluding vases, mostly hidden glasses, glasses hard to separate from the background, and images under 300x300 pixels, leaving a few hundred. From COCO they took cup and wine glass photos, removing non-glass, hidden, blurry and tiny ones, which left 55 photos, and drew 55 random painted glasses to match. Images were shown at 650 × 650 pixels.

Glass shape played no part in selection, but afterward glasses were sorted into spherical, cylindrical and conical.

![Fig 3. Examples of the three glass shapes. From left to right: spherical, cylindrical and conical. The red geometry annotations were manually created by the authors, and were used to standardize across glasses for the highlight analysis. Paintings used, from left to right: *Portret van een jongen, zittend in een raamnis en gekleed in een blauw jasje*, by *Jean Augustin Daiwaille*. 1840. *Still Life with a gilded Beer Tankard*, by *Willem Claesz. Hed*, 1634. *The White Tablecloth*, by *Jean Baptiste Siméon Chardin*, 1731. The left and middle images courtesy of The Rijksmuseum. The right image courtesy of The Art Institute of Chicago. All images reproduced under a CC0 license.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g003)

Each painted glass is traced with a red outline so all glasses can be aligned.

Annotators saw each image with the glass's outline marked, so they knew which glass to use, then painted over every visible highlight by holding the mouse button, marking each as done before moving on.

To compare, each glass was resized to the same width and height and stacked on the center. Stacking everything looked noisy, but splitting by medium and shape revealed clear patterns for painted glasses.

![Fig 4. The overlaid highlights created by users, split on media and glass shape. In general, the photographic glass shapes display more variability and do not display a clear pattern. Note that for photos, no stimuli existed with a conical shape in our set which leads to a black image, since there were no highlight-annotations. On the right, for painted glasses, we see clear patterns in the placement of highlights for each glass shape.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g004)

Photo highlights scatter, while painted highlights gather in set places for each shape.

Painters follow a stylized highlight pattern, at least for spherical and conical glasses, that is convincing and far more uniform than reality. Agreement between two annotators, measured as the overlap of their highlights divided by their combined area, averaged 0.33 for paintings versus 0.21 for photos, about 50% higher, so painted highlights are less ambiguous.

### Cultural visual ecology demonstrations

Paintings represent visual culture, and the dataset spans over 500 years. The authors examine which materials appear, how that changed over time, where materials sit on the canvas, and the automatic boxes.

#### Material presence

Across the 19,325 paintings workers identified 123,244 instances of the 15 materials, checking every material for every painting. Paintings show 5.7 different materials on average, in a bell curve with a standard deviation, the typical spread, of 2.8. Skin and fabric are most common, ceramics and food least. Fine materials were not checked exhaustively, so are not counted.

![Fig 5. The proportion of paintings in our dataset that depict at least one instance of each material.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g005)

The bars show the share of paintings containing each material.

To see which materials appear together, the authors built a co-occurrence matrix, a grid scoring each pair. If skin is shown, there is a 94% chance fabric is too.

![Fig 6. Co-occurrence matrix. Each cell equals the number of paintings where both materials are present divided by the number of paintings where one or the other material is present.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g006)

Each cell scores how often two materials share a painting.

They also measured how one material's presence predicts another, which differs by direction. If gem is present, skin appears in 99% of paintings, but given skin, gem appears in only 20%; gem and fabric match this, so gems almost always come with people but not the reverse. Given liquid, wood appears 85% of the time, recalling sea scenes or wooded rivers, but given wood, liquid appears only 34%. For food and ceramics, both in under 10% of paintings, food brings ceramics 53% of the time and ceramics bring food 33%: food is served with ceramics half the time, but that is a third of ceramics' uses.

![Fig 7. Likelihood matrix. This matrix visualizes the influence a material has on the likelihood of finding another material within the same painting, i.e., if one material on the y-axis is present, then how does this impact the presence of other materials on the x-axis? Calculated as the number of paintings where both materials are present, divided by the number of paintings that contain only one of the materials.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g007)

Each row shows how one material changes the odds of finding each other one.

#### Material presence over time

Material shares for single centuries closely matched the overall shares. T-tests, a statistical check of whether two groups truly differ, found no century significantly different, so despite changing styles, the mix of materials stayed stable over the period covered.

#### The spatial layout of materials

Painters choose where to put things, and since conventions like light direction exist, materials might follow some too. The authors drew every human box for a material, scaled to a standard canvas, as a faint rectangle, creating a material heatmap where brighter pixels mean the material is more likely there.

The 15 heatmaps confirm sky sits high and ground low, a sanity check. Skin and gem sit in the vertical middle, suggesting faces with jewelry. Most maps are roughly symmetric left to right, but glass leans toward the top left, possibly the convention of light from a top-left window, and glass windows show this bias most strongly.

![Fig 8. Material heatmaps, which illustrate the likelihood at any given pixel to find the target material at that pixel. Brighter colors indicate higher likelihoods.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g008)

Each panel maps where one material tends to appear on the canvas.

![Fig 9. Material heatmaps for glass sub categories. For glass windows, it is interesting to see the clustering in the top-left corner, which is in agreement with the artistic convention of having light come from the top left.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g009)

Glass windows cluster in the top-left corner, unlike the other glass types.

#### Automatically detected bounding boxes

On the 10% of paintings it had not trained on, FasterRCNN found 90,169 boxes, of which 24,566 remained after removing those under 50% confidence.

The human boxes do not mark every material, so the automatic boxes could not be scored against them. Instead, 50 AMT workers judged 1,500 random boxes, split into 10 sets of 150 with 10 per material; each worker saw one set and each set had 5 workers. A box was bad if its label was wrong or its edges missed the material's edges, and the order was shuffled. The 7,500 votes, 500 per material, gave an accuracy per material.

![Fig 10. Examples of detected materials in unlabeled paintings. Automatically detecting materials can be useful for content retrieval for digital art history and for filtering online galleries by viewer interests.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g010)

The examples show labeled boxes the network placed on new paintings.

![Fig 11. In the bar graph, the accuracy for automatically detected bounding boxes is displayed in the same order as in Fig 5. The values were derived from human quality votes. On the right, we compare the material heatmaps for fabric between the automated and the human annotation bounding boxes. From left to right, top to bottom: *Lake George*, by *John William Casilear*, 1857. *Man with a Celestial Globe*, by *Nicolaes Eliasz Pickenoy*, 1624. *A Seven-Part Decorative Sequence: An Interior*, by *Dirck van Delen*, 1631. *Thomas Howard, 2nd Earl of Arundel*, by *Anthony van Dyck*, 1620. *The Poultry Seller*, by *Cornelis Jacobsz. Delff*, 1631. First and second digital image courtesy of The Metropolitan Museum of Art. Third and last image courtesy of The Rijksmusuem. Fourth image courty of the Getty’s Open Content Program. All images reproduced under a CC0 license.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g011)

The bars give accuracy per material, and the fabric heatmaps from automatic and human boxes look alike.

Workers agreed 80% of the time, 4 of 5 on average, and mean accuracy was 0.55. Not high, but it shows FasterRCNN can find materials in paintings with no changes to its design or settings, promising for a tool made for objects in photos, and further training would likely help. The automatic boxes' layout closely matches the human one, as the fabric heatmaps show.

### Computer vision demonstrations

The authors extract outlines with tools made for photos, then test paintings for automatic material classification.

#### Extracting polygon segmentations

Beyond boxes come segments, polygon outlines that trace a material's exact shape and help reason about region boundaries and shapes. Drawing them by hand is costly, so recent work seeks cheaper ways, such as interactive segmentation, which turns a few user inputs into a full outline.

The authors fed the extreme clicks into such methods and compared the results with 4,500 careful human outlines from the same paintings, made in that earlier study. Both GrabCut, a classic method that separates an object from its background by color, and DEXTR, a deep learning method that turns four extreme points into an outline, did well, and DEXTR transferred well to paintings despite training only on photos of objects. Quality was measured by intersection over union (IOU), the shared area of predicted and true outlines divided by their combined area, averaged over classes as mIOU. GrabCut from a plain box scored 44.1%, GrabCut with extreme points 72.4%, DEXTR trained on Pascal-SBD or COCO 74.3% and 76.4%, and DEXTR further trained on paintings 78.4%, ranging by class from 67.4% for wood to 87.5% for food. The outlines will be released with the dataset.

![Fig 12. Segmentation visualizations. Left to right: Original Image, Ground Truth Segment, Grabcut Extr Segment, DEXTR COCO Segment. Both Grabcut and DEXTR use extreme points as input. For evaluation, the extreme points are generated synthetically from the ground truth segments. The IOU for each segmentation is shown in the bottom right corner. Top image: *Dance before a Fountain*, by *Nicolas Lancret*, 1724, Digital image courtesy of the Getty’s Open Content Program. Bottom image: *Still life with fish*, by *Pieter van Noort*, 1660, Het Rijksmusuem. Images reproduced under a CC0 license.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g012)

The rows compare the true outline with GrabCut's and DEXTR's, each with its IOU score.

#### Learning robust cues for finegrained fabric classification

Sorting images by content is a standard computer task, and fine-grained classification, telling apart types within one category like bird species, now draws attention. Coarse material classifiers can lean on context alone, since a shirt on a person is likely fabric, but fine types share context, as both velvet and satin shirts are worn, so a classifier must use cues from the material itself.

This raises two possibilities. First, since paintings emphasize the cues perception relies on, a network trained on them may learn sturdier features. Second, showing what a good fine-grained classifier looks at might uncover hidden cues of perception, as window highlights proved a cue for glass gloss; the visual system likely uses many cues still unknown.

The task was telling cotton/wool from silk/satin, the latter recognizable by local cues like highlights, which artists place carefully. The authors trained one model on about 1,000 high-resolution Creative Commons Flickr photos of these fabrics and clothes, filtered by hand, and another on 1,000 matching paintings from the dataset. Two experiments together suggest the painting-trained classifier is sturdier and that its features could reveal cues people use.

The first tested generalization, how well a classifier handles images unlike its training images; one with robust features beats one relying on chance correlations. Both were tested on 1,000 photos and 1,000 paintings. Performance was measured with the F1 score, a 0 to 100% measure combining how many cases of a class it catches and how many of its picks are correct.

| | Photo → Photo | Painting → Painting |
|---|---|---|
| MEAN F1 Score | 79.6% | 80.5% |
| | Photo → Painting | Painting → Photo |
| MEAN F1 Score | 49.5% | 57.8% |

Both classifiers do equally well on their own medium, but across media the painting-trained one does better, suggesting more general features.

The confusion matrices, tables of what each true class was predicted as, show the photo classifier on paintings strongly favors satin: only 21% of cotton was called cotton and 79% satin, giving class F1 scores of 31.91 and 67.01. The authors suspect it relies on misleading cues like background or clothing shape. The painting classifier on photos is balanced, with 57–59% correct for each class.

The second experiment asked whether humans find each classifier's cues meaningful, expecting them to prefer the painting classifier's. The authors used GradCAM, a technique that highlights the image regions a network relied on for a decision, making evidence heatmaps from high-resolution 1024 × 1024 images. Clear, sensible cues would mean a good representation. Workers saw each test image with only the regions more than 1.5 standard deviations above the average heat shown, and picked "the image that contains the regions that look the most like" the target fabric. Of 85 participants, 57 passed a check of spending over 1 second per trial on average.

![Fig 13. Visualization of cues used by classifiers. Left to right: Original Image, Masked Image (Painting Classifier), Masked Image (Photo Classifier). The unmasked regions represent evidence used by the classifiers for predicting “silk/satin” in this particular image. See main text for details. Image from *Interior of the Laurenskerk at Rotterdam*, by *Anthonie De Lorme, with figures attributed to Ludolf de Jongh*, 1662. Digital image courtesy of the Getty’s Open Content Program, reproduced under a CC0 license.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g013)

The masks show which parts of a church interior each classifier used as evidence for silk/satin.

Overall, the painting classifier's evidence matched what humans preferred, implying paintings teach more perceptually relevant cues and could help find unknown ones.

![Fig 14. Human preference for classification cues used by each classifier. The y-axis represents how often humans prefer the cues from a classifier trained on the same domain as the test images. For example, the first bar indicates that in 73.2% of the cases, humans preferred cues from the classifier trained on paintings when classifying wool/cotton paintings (and thus, the inverse, that in 26.8% of the cases, humans preferred cues from the photo classifier.) Interestingly, note the last column—humans equally prefer cues used by both classifiers for classifying silk/satin photos despite the painting classifier never seeing a photo during training.](https://journals.plos.org/plosone/article/figure/image?size=large&id=10.1371/journal.pone.0255109.g014)

The bars show how often people preferred the classifier trained on the test images' own medium, 73.2% for cotton/wool paintings.

Domain shift means each classifier should win on its own medium, but for silk/satin photos users had no preference, so the painting classifier, never shown a photo, gave cues just as informative. Either it learned human-readable cues for satin, or the photo classifier used hard-to-read context. Users said they preferred the network picking out regions of the target fabric, so the painting network seems to judge fabric by its appearance rather than context.

## Conclusion

The authors present the MIP dataset of painted materials across time, browsable at [materialsinpaintings.tudelft.nl](https://materialsinpaintings.tudelft.nl/). It holds 19,325 high-resolution paintings and, unlike earlier painting datasets, exhaustive labels for 15 materials in every painting, plus 227,810 human boxes and 94,000 automatic ones, all labeled and half with fine labels.

The findings matter in themselves but together show how widely such a dataset can serve, and the authors hope it spurs research across disciplines. Paintings interest not only art history but perception, revealing cues the visual system may use, and computer programs trained on paintings appear to use cues closer to human vision than those trained on photos, which might also help models that generate images. The authors hope MIP drives research across art history, human perception and computer vision.
