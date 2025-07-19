from django.db import models
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError


class ReferenceBibliographique(models.Model):
    nom = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.nom[:50] + "..." if len(self.nom) > 50 else self.nom
    
    class Meta:
        verbose_name = "Référence Bibliographique"
        verbose_name_plural = "Références Bibliographiques"


class MotCle(models.Model):
    text = models.CharField(max_length=255)  # Changed from TextField to CharField with max_length
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.text
    
    class Meta:
        verbose_name = "Mot Clé"
        verbose_name_plural = "Mots Clés"
        unique_together = ['text']  # Prevent duplicate keywords


class Institution(models.Model):
    nom = models.CharField(max_length=255, blank=True)  # Changed from TextField
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.nom or "Institution sans nom"
    
    class Meta:
        unique_together = ['nom']  # Prevent duplicate institutions


class Auteur(models.Model):
    nom = models.CharField(max_length=255)  # Changed from TextField
    institutions = models.ManyToManyField(Institution, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.nom
    
    class Meta:
        unique_together = ['nom']  # Prevent duplicate authors


class Article(models.Model):
    titre = models.CharField(max_length=500)  # Increased max_length
    resume = models.TextField(blank=True)
    text_integral = models.TextField(blank=True)
    url = models.URLField(max_length=500, validators=[URLValidator()])  # Changed to URLField with validation
    date_de_publication = models.DateField(null=True, blank=True)
    mot_cles = models.ManyToManyField(MotCle, blank=True)
    auteurs = models.ManyToManyField(Auteur, blank=True)
    references_bibliographique = models.ManyToManyField(ReferenceBibliographique, blank=True)
    is_validated = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.titre
    
    def clean(self):
        if not self.titre or not self.titre.strip():
            raise ValidationError("Le titre ne peut pas être vide.")
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['titre', 'url']  # Prevent duplicate articles


class UploadedArticle(models.Model):
    file = models.FileField(upload_to='EchantillonsArticlesScrapping/')  # Removed leading ./
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Article uploadé: {self.file.name}"