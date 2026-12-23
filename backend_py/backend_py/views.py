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
from google.genai.types import HttpOptions, Part, GenerateContentConfig, RawReferenceImage
from google.genai import types

# Helpers
from .helpers import react_component_names, save_prompt

PROJECT_ID = os.getenv('PROJECT_ID')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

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
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="us-central1");
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=[
                types.Part.from_bytes(data=image_data, mime_type='image/png'),
                types.Part.from_text(text=prompt)
            ],
            config=GenerateContentConfig(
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
    number_of_images = data.get('numberOfImages', None)
    resolution = data.get('resolution', '1K') # "1K", "2K", "4K"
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

    if modelName in ("gemini-2.5-flash-image", "gemini-3-pro-image-preview", "gemini-3.1-flash-image-preview"):
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model=modelName,
            contents=[text],
            config=types.GenerateContentConfig(
                tools=[{"google_search": {}}] if ("gemini-3-pro-image-preview" in modelName) else None,
                response_modalities=['TEXT', 'IMAGE'],
                image_config={'image_size': resolution} if ("gemini-3-pro-image-preview" in modelName) else None,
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
    else:
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="us-central1");
        # Generate Image using other models
        response = client.models.generate_images(
            model=modelName,
            prompt=text,
            config=types.GenerateImagesConfig(
                number_of_images=number_of_images,
                include_rai_reason=True,
                output_mime_type='image/jpeg',
            ),
        )
        print(response)

        for i, img in enumerate(response.generated_images, start=1):
            fileImg = output_dir / f"{fileName}__{i}.png"
            with open(fileImg, "wb") as f:
                f.write(img.image.image_bytes)

            save_prompt(
                fileName + f"__{i}",
                img.enhanced_prompt or text,
                "geminiai",
                "generated-images",
                {
                    "aiModel": modelName,
                    "imageType": "generated-images",
                    "ai": "geminiai",
                }
            )
            print(f"Created output image {i} using {len(img.image.image_bytes)} bytes")
            saved_paths.append(f"/images/generated-images/geminiai/{fileName}__{i}.png")

    return JsonResponse({'success': True, 'message': saved_paths, 'ai': 'geminiai'})

@csrf_exempt
def editImage(request):
    uniqueId = str(uuid.uuid4())
    image_file = request.FILES['file']
    image_bytes = image_file.read()
    image_fileSecond_bytes = request.FILES['fileSecond'].read() if 'fileSecond' in request.FILES else None
    text = request.POST.get('prompt')
    modelName = request.POST.get('modelName')
    number_of_images = request.POST.get('numberOfImages', None)
    resolution = request.POST.get('resolution', '1K') # "1K", "2K", "4K"

    print(f"Uploaded image size: {len(image_bytes)} bytes")
    print(f"text: {text}")
    print(f"modelName: {modelName}")
    print(f"number_of_images: {number_of_images}")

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

    if modelName in ("gemini-2.5-flash-image", "gemini-3-pro-image-preview", "gemini-3.1-flash-image-preview"):
        client = genai.Client(api_key=GEMINI_API_KEY, http_options={'api_version': 'v1alpha'})
        response = client.models.generate_content(
            model=modelName,
            contents=[
                types.Part.from_text(text=text),
                types.Part.from_bytes(data=image_bytes, mime_type="image/png", media_resolution=types.MediaResolution.MEDIA_RESOLUTION_HIGH),
                *(
                    [types.Part.from_bytes(data=image_fileSecond_bytes, mime_type="image/png")]
                    if image_fileSecond_bytes else []
                )
            ],
            config=types.GenerateContentConfig(
                tools=[{"google_search": {}}] if ("gemini-3-pro-image-preview" in modelName or "gemini-3.1-flash-image-preview" in modelName) else None,
                response_modalities=['TEXT', 'IMAGE'],
                image_config={'image_size': resolution} if ("gemini-3-pro-image-preview" in modelName or "gemini-3.1-flash-image-preview" in modelName) else None,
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
    else:
        client = genai.Client(vertexai=True, project=PROJECT_ID, location="us-central1");
        # Edit Image
        raw_ref_image = RawReferenceImage(
            reference_id=1,
            reference_image=types.Image(image_bytes=image_bytes),
        )

        response = client.models.edit_image(
            model=modelName,
            prompt=text,
            reference_images=[raw_ref_image],
            config=types.EditImageConfig(
                # edit_mode= "EDIT_MODE_INPAINT_INSERTION",
                # person_generation="allow_all",
                number_of_images=number_of_images,
                include_rai_reason=True,
                output_mime_type='image/png',
                # output_compression_quality=100
            ),
        )
        print(response)

        for i, img in enumerate(response.generated_images, start=1):
            fileImg = output_dir / f"{fileName}__{i}.png"

            with open(fileImg, "wb") as f:
                f.write(img.image.image_bytes)

            save_prompt(
                fileName + f"__{i}",
                img.enhanced_prompt or text,
                "geminiai",
                "edited-images",
                {
                    "aiModel": modelName,
                    "imageType": "edited-images",
                    "ai": "geminiai",
                }
            )
            print(f"Created output image {i} using {len(img.image.image_bytes)} bytes")

            saved_paths.append(f"/images/edited-images/geminiai/{fileName}__{i}.png")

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

    client = genai.Client()

    try:
        operation = client.models.generate_videos(
            prompt=text,
            model=modelName,
            image=types.Image(image_bytes=image_bytes, mime_type=image_mime_type),
            # source=types.GenerateVideosSource(
            #     prompt=text,
            #     image=types.Image(image_bytes=image_bytes, mime_type=image_mime_type),
            #     # video=
            # ),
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

    # video.video.save(f"{output_dir / fileName}.mp4")
    for i, video in enumerate(operation.response.generated_videos, start=1):
        video_uri = video.video.uri
        print(f'Downloading video {i} from {video_uri}...')
        import urllib.request
        with urllib.request.urlopen(f"{video_uri}&key={GEMINI_API_KEY}") as response:
            video_data = response.read()
            filePath = output_dir / f"{fileName}__{i}.mp4"
            with open(filePath, "wb") as video_file:
                video_file.write(video_data)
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