from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('journal', '0001_initial')]
    operations = [
        migrations.CreateModel(
            name='MarkChange',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('actor', models.CharField(max_length=150)),
                ('lesson_label', models.TextField()),
                ('student_label', models.TextField()),
                *[(field, models.CharField(blank=True, max_length=10, choices=[
                    ('present', 'Присутствовал'), ('absent', 'Отсутствовал'),
                    ('excused', 'Уважительный пропуск'),
                ])) for field in ('before', 'after')],
            ],
        ),
    ]
