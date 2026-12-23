from django.http import HttpResponse
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import base64
import json
import uuid
import time
from pathlib import Path
import argparse
import os
from datetime import datetime
from django.conf import settings

# GeminiAI
from google import genai
from google.genai import types

# Helpers
from .helpers import react_component_names, save_prompt

PROJECT_ID = os.getenv('PROJECT_ID')

# gemini-3.1-flash-lite-image only supports 1K, so it does not get a resolution
RESOLUTION_MODELS = ("gemini-3-pro-image", "gemini-3.1-flash-image")

def get_client(location="global"):
    # Gemini platform (formerly Vertex AI): billed to the Google Cloud project, not to AI Studio credits
    return genai.Client(enterprise=True, project=PROJECT_ID, location=location)

@csrf_exempt
def handleImage(request):
    if request.method == 'POST' and request.FILES['file']:
        image_file = request.FILES['file']
        image_data = image_file.read()

        prompt = (
            f"Based on the provided image, what JavaScript component can it be? "
            f"Return a JSON object with keys: name, description. "
            f"'name' should only have one of these: {', '.join(react_component_names)}. "
            f"'description' should outline the image content and if any javascript functionalities, "
            f"explicit css styles (example: color, background, font-size, width, display, position etc.)"
        )
        client = get_client()
        response = client.models.generate_content(
            model='gemini-3.8-flash',
            contents=[
                types.Part.from_bytes(data=image_data, mime_type='image/png'),
                types.Part.from_text(text=prompt)
            ],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            )
        )

        json_string = response.text
        res = json.loads(json_string)

        return JsonResponse({'success': True, 'message': 'Image converted to base64', 'data': res, 'ai': 'geminiai'})
    else:
        return JsonResponse({'success': False, 'message': 'No image provided', 'ai': 'geminiai'})

def helloworld(request):
    print(request)
    return HttpResponse(f"Hello, world! Env var PROJECT_ID:{PROJECT_ID}, DIRECTORY: {os.getcwd()}")

@csrf_exempt
def generateImage(request):
    data = json.loads(request.body)
    text = data.get('prompt', None)
    modelName = data.get('modelName', None)
    resolution = data.get('resolution') or '1K' # "1K", "2K", "4K"
    uniqueId = str(uuid.uuid4())

    dirrProject = Path(settings.BASE_DIR_PROJECT)
    output_dir = dirrProject / "frontend" / "public" / "images" / "generated-images" / "geminiai"
    output_dir.mkdir(parents=True, exist_ok=True)

    fileName = (
        '_'.join(text.split(" ")[:5])
        .replace(r"[^\w\s]+", "")
        .lower()
    )
    fileName += f"___{uniqueId}"

    saved_paths = []

    client = get_client()
    response = client.models.generate_content(
        model=modelName,
        contents=[text],
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}] if modelName == "gemini-3-pro-image" else None,
            response_modalities=['TEXT', 'IMAGE'],
            image_config={'image_size': resolution} if modelName in RESOLUTION_MODELS else None,
        )
    )
    print(response)

    prompt_text = text  # Default to original prompt
    for part in response.parts:
        if part.text is not None:
            prompt_text = part.text or text
        elif part.inline_data is not None:
            image = part.as_image()
            image.save(f"{output_dir / fileName}.png")
            saved_paths.append(f"/images/generated-images/geminiai/{fileName}.png")
            # Save prompt when image is actually saved
            save_prompt(
                fileName,
                prompt_text,
                "geminiai",
                "generated-images",
                {
                    "aiModel": modelName,
                    "imageType": "generated-images",
                    "ai": "geminiai",
                }
            )

    return JsonResponse({'success': True, 'message': saved_paths, 'ai': 'geminiai'})

@csrf_exempt
def editImage(request):
    uniqueId = str(uuid.uuid4())
    image_file = request.FILES['file']
    image_bytes = image_file.read()
    image_fileSecond_bytes = request.FILES['fileSecond'].read() if 'fileSecond' in request.FILES else None
    text = request.POST.get('prompt')
    modelName = request.POST.get('modelName')
    resolution = request.POST.get('resolution') or '1K' # "1K", "2K", "4K"

    print(f"Uploaded image size: {len(image_bytes)} bytes")
    print(f"text: {text}")
    print(f"modelName: {modelName}")

    dirrProject = Path(settings.BASE_DIR_PROJECT)
    output_dir = dirrProject / "frontend" / "public" / "images" / "edited-images" / "geminiai"
    output_dir.mkdir(parents=True, exist_ok=True)

    fileName = (
        '_'.join(text.split(" ")[:5])
        .replace(r"[^\w\s]+", "")
        .lower()
    )
    fileName += f"___{uniqueId}"
    saved_paths = []

    client = get_client()
    response = client.models.generate_content(
        model=modelName,
        contents=[
            types.Part.from_text(text=text),
            types.Part.from_bytes(data=image_bytes, mime_type="image/png"),
            *(
                [types.Part.from_bytes(data=image_fileSecond_bytes, mime_type="image/png")]
                if image_fileSecond_bytes else []
            )
        ],
        config=types.GenerateContentConfig(
            tools=[{"google_search": {}}] if modelName in RESOLUTION_MODELS else None,
            response_modalities=['TEXT', 'IMAGE'],
            image_config={'image_size': resolution} if modelName in RESOLUTION_MODELS else None,
        ),
    )
    print(f"Response editImage: {response}")

    prompt_text = text  # Default to original prompt
    for part in response.parts:
        if part.text is not None:
            prompt_text = part.text or text
        elif part.inline_data is not None:
            image = part.as_image()
            image.save(f"{output_dir / fileName}.png")
            saved_paths.append(f"/images/edited-images/geminiai/{fileName}.png")
            # Save prompt when image is actually saved
            save_prompt(
                fileName,
                prompt_text,
                "geminiai",
                "edited-images",
                {
                    "aiModel": modelName,
                    "imageType": "edited-images",
                    "ai": "geminiai",
                }
            )

    return JsonResponse({'success': True, 'message': saved_paths, 'ai': 'geminiai'})

@csrf_exempt
def get_saved_media(request):
    dirrProject = Path(settings.BASE_DIR_PROJECT)
    imgTypeDirr = request.GET.get('images')
    imageFolderPath = Path(dirrProject / 'frontend' / 'public' / 'images' / imgTypeDirr / 'geminiai')

    if not imageFolderPath.exists():
        json_file_path = str(dirrProject / 'backend' / 'prompts.json')
        with open(json_file_path, 'r') as file:
            imagePromts = json.load(file)
        return JsonResponse({'success': True, 'imageFiles': [], 'imagePromts': imagePromts, 'ai': 'geminiai'})

    allowed_extensions = ['.png', '.jpeg', '.jpg', '.webp']

    imageFiles = []
    for f in imageFolderPath.iterdir():
        if f.is_file() and f.suffix.lower() in allowed_extensions:
            try:
                stat = f.stat()
                # Convert timestamp to ISO 8601 format with Z timezone (e.g., 2024-05-07T20:38:54.662Z)
                timestamp = stat.st_mtime
                dt = datetime.fromtimestamp(timestamp)
                # Format as ISO 8601 with milliseconds and Z timezone
                createdAt = dt.strftime('%Y-%m-%dT%H:%M:%S') + '.' + f'{dt.microsecond // 1000:03d}' + 'Z'
                imageFiles.append({'filename': f.name, 'createdAt': createdAt})
            except OSError:
                # If we can't get file stats, still include the file but without createdAt
                imageFiles.append({'filename': f.name, 'createdAt': None})

    # Sort from newest to oldest by creation date
    imageFiles.sort(key=lambda x: x['createdAt'] if x['createdAt'] is not None else '', reverse=True)

    json_file_path = str(dirrProject / 'backend' / 'prompts.json')
    with open(json_file_path, 'r') as file:
        imagePromts = json.load(file)

    return JsonResponse({'success': True, 'imageFiles': imageFiles, 'imagePromts': imagePromts, 'ai': 'geminiai'})

@csrf_exempt
def generateVideo(request):
    uniqueId = str(uuid.uuid4())

    # image_bytes = image_file.read()
    # image_file = request.FILES['file']
    files = request.FILES.getlist('file')
    image_bytes = files[0].read()
    image_mime_type = files[0].content_type or 'image/png'
    # video_file = request.FILES['video']
    # video_bytes=video_file.read()
    text = request.POST.get('prompt')
    negative_prompt = request.POST.get('negative_prompt', None)
    modelName = request.POST.get('modelName')
    # number_of_videos = request.POST.get('number_of_videos', 1)
    duration_seconds = request.POST.get('duration_seconds', 4) # "4", "6", "8".

    # return JsonResponse({'success': True, 'message': {'image_bytes': len(image_bytes), 'text': text, 'negative_prompt': negative_prompt, 'modelName': modelName, 'duration_seconds': duration_seconds}, 'ai': 'geminiai'})

    client = get_client("us-central1") # the only location that supports Veo 3.1

    try:
        operation = client.models.generate_videos(
            model=modelName,
            source=types.GenerateVideosSource(
                prompt=text,
                image=types.Image(image_bytes=image_bytes, mime_type=image_mime_type),
            ),
            config=types.GenerateVideosConfig(
                # number_of_videos=number_of_videos,
                duration_seconds=duration_seconds,
                # person_generation='allow_adult'
                negative_prompt=negative_prompt
                # enhance_prompt=enhance_prompt # True
                # generate_audio=generate_audio # True
                # last_frame=fileLastFrame_bytes
                # reference_images: Optional[list[VideoGenerationReferenceImage]] = Field(
                #     default=None,
                #     description="""The images to use as the references to generate the videos.
                #     If this field is provided, the text prompt field must also be provided.
                #     The image, video, or last_frame field are not supported. Each image must
                #     be associated with a type. Veo 2 supports up to 3 asset images *or* 1
                #     style image.""",
                # )
            ),
        )

    except Exception as e:
        return JsonResponse(
            {
                "success": False,
                "error": "Error generating video",
                "details": str(e),
            },
            status=500
        )

    print(f'operation init:', operation)
    # Poll the operation status until the video is ready.
    while not operation.done:
        print("Waiting for video generation to complete...")
        print(f'operation while:', operation)
        time.sleep(5)
        operation = client.operations.get(operation)

    if operation.response and operation.response.rai_media_filtered_reasons:
        return JsonResponse(
            {
                "success": False,
                "error": "Error generating video",
                "details": str(operation.response.rai_media_filtered_reasons),
            },
            status=400
        )

    dirrProject = Path(settings.BASE_DIR_PROJECT)
    output_dir = dirrProject / "frontend" / "public" / "videos" / "geminiai"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f'operation done:', operation)
    # video = operation.response.generated_videos[0] # get the first one # tbd: not working?
    fileName = (
        '_'.join(text.split(" ")[:5])
        .replace(r"[^\w\s]+", "")
        .lower()
    )
    fileName += f"___{uniqueId}"
    saved_paths = []

    # The Gemini platform returns the video itself unless output_gcs_uri is set
    for i, video in enumerate(operation.response.generated_videos, start=1):
        filePath = output_dir / f"{fileName}__{i}.mp4"
        video.video.save(str(filePath))
        print(f"Saved video {i} to {filePath}")
        saved_paths.append(f"/videos/geminiai/{fileName}__{i}.mp4")
        # Save prompt when video is actually saved
        save_prompt(
            fileName + f"__{i}",
            text,
            "geminiai",
            "generated-videos",
        )

    return JsonResponse({'success': True, 'message': saved_paths, 'ai': 'geminiai'})