# Project viva: questions and answers

1. **What problem does Lumina XAI address?** It demonstrates chest X-ray binary classification with a visual model-attention explanation.
2. **What is a CNN?** A neural network using learned spatial filters to detect image patterns hierarchically.
3. **Why use convolution for images?** Local connectivity and shared filters reduce parameters while exploiting spatial structure.
4. **What is pooling?** A downsampling operation that reduces feature map dimensions and computation.
5. **What is MobileNetV2?** A mobile-oriented CNN using depthwise separable convolutions and inverted residual blocks.
6. **What is a depthwise separable convolution?** A per-channel spatial convolution followed by a pointwise channel mixing convolution.
7. **What is transfer learning?** Reusing features from a model pretrained on a large dataset and adapting its head to a new task.
8. **Why freeze the pretrained base initially?** It preserves general features while the smaller task-specific head learns.
9. **What is fine-tuning?** Unfreezing selected pretrained layers and updating them with a small learning rate.
10. **Why use 224 × 224 images?** It is the conventional MobileNetV2 input scale and limits compute and memory.
11. **Why preprocess with MobileNetV2 preprocessing?** It scales pixels to the range and distribution expected by pretrained weights.
12. **What does sigmoid output mean here?** A score treated as the model's PNEUMONIA class score; the NORMAL score is its complement.
13. **What is binary cross-entropy?** A loss comparing a binary target with a predicted sigmoid score.
14. **Why use class weights?** To give greater loss importance to the less frequent class during training.
15. **What is data augmentation?** Label-preserving image transformations used only on training inputs to reduce overfitting.
16. **What is overfitting?** Learning training-specific patterns that fail to generalize to unseen examples.
17. **What does early stopping do?** It stops training when validation performance no longer improves and can restore best weights.
18. **What is Grad-CAM?** A gradient-weighted activation map showing spatial regions influencing a target class score.
19. **Is a Grad-CAM highlight a disease location?** No. It represents model attention and is not confirmed pathology.
20. **Why keep the original test split separate?** It estimates generalization after model choices are made without fitting to test labels.
21. **What is accuracy?** The fraction of all predictions that are correct.
22. **What is precision?** Of predicted positive cases, the fraction that are truly positive.
23. **What is recall/sensitivity?** Of actual positive cases, the fraction detected; specificity measures the correctly rejected negatives.
24. **What is ROC-AUC?** The area under the ROC curve, summarizing ranking of positive versus negative cases across thresholds.
25. **What role do FastAPI and Render play?** FastAPI exposes inference through HTTP endpoints; Render can host the backend service, subject to model and memory availability.
