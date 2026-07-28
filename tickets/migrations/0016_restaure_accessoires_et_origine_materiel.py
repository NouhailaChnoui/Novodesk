from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('tickets', '0015_seed_accessoires_type_poste_conversion_donnees'),
    ]

    operations = [
        # Renomme "condition" en "origine" (préserve les valeurs existantes,
        # contrairement à un Remove + Add qui les aurait perdues).
        migrations.RenameField(
            model_name='materiel',
            old_name='condition',
            new_name='origine',
        ),
        migrations.AlterField(
            model_name='materiel',
            name='origine',
            field=models.CharField(
                blank=True,
                choices=[('neuf', 'Neuf'), ('occasion', 'Occasion'), ('premiere_main', 'Première main')],
                max_length=20, null=True,
                verbose_name='Origine (Neuf / Occasion / Première main)',
            ),
        ),
        # Restaure les champs accessoires (téléphonie/réseau) directement sur
        # chaque matériel, en plus de la possibilité de les tracer comme des
        # matériels indépendants (Type de Poste = GSM, Carte SIM, Modem...).
        migrations.AddField(
            model_name='materiel',
            name='n_tel',
            field=models.CharField(blank=True, max_length=30, null=True, verbose_name='N° Téléphone'),
        ),
        migrations.AddField(
            model_name='materiel',
            name='n_orange',
            field=models.CharField(blank=True, max_length=30, null=True, verbose_name='N° Orange'),
        ),
        migrations.AddField(
            model_name='materiel',
            name='gsm',
            field=models.CharField(blank=True, max_length=30, null=True, verbose_name='GSM'),
        ),
        migrations.AddField(
            model_name='materiel',
            name='telephone_fixe',
            field=models.CharField(blank=True, max_length=30, null=True, verbose_name='Téléphone Fixe'),
        ),
        migrations.AddField(
            model_name='materiel',
            name='puce_presente',
            field=models.BooleanField(default=True, verbose_name='Puce présente'),
        ),
        migrations.AddField(
            model_name='materiel',
            name='modem_fonctionnel',
            field=models.BooleanField(default=True, verbose_name='Modem fonctionnel'),
        ),
        migrations.AddField(
            model_name='materiel',
            name='pc_fonctionnel',
            field=models.BooleanField(default=True, verbose_name='PC fonctionnel'),
        ),
    ]
