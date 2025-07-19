from rest_framework import serializers
from django.db import transaction
from .models import Article, MotCle, Institution, ReferenceBibliographique, Auteur


class MotCleSerializer(serializers.ModelSerializer):
    class Meta:
        model = MotCle
        fields = "__all__"


class InstitutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Institution
        fields = "__all__"


class ReferenceBibliographiqueSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReferenceBibliographique
        fields = "__all__"


class AuteurSerializer(serializers.ModelSerializer):
    institutions = InstitutionSerializer(many=True)

    class Meta:
        model = Auteur
        fields = "__all__"


class ArticleSerializer(serializers.ModelSerializer):
    mot_cles = MotCleSerializer(many=True, required=False)
    auteurs = AuteurSerializer(many=True, required=False)
    references_bibliographique = ReferenceBibliographiqueSerializer(many=True, required=False)

    class Meta:
        model = Article
        fields = "__all__"
    
    @transaction.atomic
    def create(self, validated_data):
        mot_cles_data = validated_data.pop('mot_cles', [])
        auteurs_data = validated_data.pop('auteurs', [])
        references_data = validated_data.pop('references_bibliographique', [])
        
        # Create article instance
        article_instance = Article.objects.create(**validated_data)
        
        # Handle keywords - get or create to avoid duplicates
        for mot_cle_data in mot_cles_data:
            mot_cle, created = MotCle.objects.get_or_create(
                text=mot_cle_data['text']
            )
            article_instance.mot_cles.add(mot_cle)
            
        # Handle authors and their institutions
        for auteur_data in auteurs_data:
            institutions_data = auteur_data.pop('institutions', [])
            
            # Get or create author
            auteur, created = Auteur.objects.get_or_create(
                nom=auteur_data['nom']
            )
            
            # Handle institutions for this author
            for institution_data in institutions_data:
                institution, created = Institution.objects.get_or_create(
                    nom=institution_data['nom']
                )
                auteur.institutions.add(institution)
            
            article_instance.auteurs.add(auteur)
        
        # Handle references
        for reference_data in references_data:
            reference, created = ReferenceBibliographique.objects.get_or_create(
                nom=reference_data['nom']
            )
            article_instance.references_bibliographique.add(reference)
        
        return article_instance
    
    @transaction.atomic
    def update(self, instance, validated_data):
        mot_cles_data = validated_data.pop('mot_cles', [])
        auteurs_data = validated_data.pop('auteurs', [])
        references_data = validated_data.pop('references_bibliographique', [])
        
        # Update basic fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Clear existing relationships if new data is provided
        if mot_cles_data:
            instance.mot_cles.clear()
            for mot_cle_data in mot_cles_data:
                mot_cle, created = MotCle.objects.get_or_create(
                    text=mot_cle_data['text']
                )
                instance.mot_cles.add(mot_cle)
        
        if auteurs_data:
            instance.auteurs.clear()
            for auteur_data in auteurs_data:
                institutions_data = auteur_data.pop('institutions', [])
                auteur, created = Auteur.objects.get_or_create(
                    nom=auteur_data['nom']
                )
                for institution_data in institutions_data:
                    institution, created = Institution.objects.get_or_create(
                        nom=institution_data['nom']
                    )
                    auteur.institutions.add(institution)
                instance.auteurs.add(auteur)
        
        if references_data:
            instance.references_bibliographique.clear()
            for reference_data in references_data:
                reference, created = ReferenceBibliographique.objects.get_or_create(
                    nom=reference_data['nom']
                )
                instance.references_bibliographique.add(reference)
        
        return instance
