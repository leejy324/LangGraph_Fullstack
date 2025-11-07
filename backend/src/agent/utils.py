from typing import Any, Dict, List

# LangChain的AnyMessage是一个联合类型（Union Type），它可以表示多种不同类型的消息对象，可以是AIMessage、HumanMessage等
from langchain_core.messages import AnyMessage, AIMessage, HumanMessage


def get_research_topic(messages: List[AnyMessage]) -> str:
    """
    Get the research topic from the messages.
    """
  # check if request has a history and combine the messages into a single string
    # 在LangChain的消息系统中，HumanMessage对象有content属性存储用户输入的文本，AIMessage对象有content属性存储AI生成的回复文本，所有继承自AnyMessage的消息类型都有content属性
    if len(messages) == 1:
        research_topic = messages[-1].content
    else:
        research_topic = ""
        for message in messages:
            if isinstance(message, HumanMessage):
                research_topic += f"User: {message.content}\n"
            elif isinstance(message, AIMessage):
                research_topic += f"Assistant: {message.content}\n"
    return research_topic


def resolve_urls(urls_to_resolve: List[Any], id: int) -> Dict[str, str]:
    """
    Create a map of the vertex ai search urls (very long) to a short url with a unique id for each url.
    Ensures each original URL gets a consistent shortened form while maintaining uniqueness.
    """
    prefix = f"https://vertexaisearch.cloud.google.com/id/"

    # urls_to_resolve的示例结构：
    #   urls_to_resolve = [
    #       GroundingChunk(web=WebMetadata(uri="https://example.com/article1", title="Article 1")),
    #       GroundingChunk(web=WebMetadata(uri="https://news.com/story", title="News Story"))
    #   ]
    urls = [site.web.uri for site in urls_to_resolve]

    # Create a dictionary that maps each unique URL to its first occurrence index
    resolved_map = {}
    for idx, url in enumerate(urls):
        if url not in resolved_map:
            resolved_map[url] = f"{prefix}{id}-{idx}"

    return resolved_map


def insert_citation_markers(text, citations_list):
    """
    Inserts citation markers into a text string based on start and end indices.

    Args:
        text (str): The original text string.
        citations_list (list): A list of dictionaries, where each dictionary
                               contains 'start_index', 'end_index', and
                               'segment_string' (the marker to insert).
                               Indices are assumed to be for the original text.

    Returns:
        str: The text with citation markers inserted.
    """
    # 按照结束索引（end_index）降序排序引用，目的是实现从后往前处理引用
    # 如果结束索引相同，则按照开始索引（start_index）降序进行次要排序
    # 这样做可以确保在字符串末尾的插入操作不会影响到前面部分还需要处理的字符串的索引
    # sorted()返回一个新的排好序的列表（不修改原列表）
    # citations_list是经由get_citations函数返回的嵌套着词典的列表
    sorted_citations = sorted(
        # (c["end_index"], c["start_index"]) - 返回一个元组，包含两个值，用于排序
        # 每个引用 c 被转换为元组：(end_index, start_index)，先按end_index排序，再按start_index排序
        citations_list, key=lambda c: (c["end_index"], c["start_index"]), reverse=True
    )

    modified_text = text
    for citation_info in sorted_citations:
      # 获取当前引用的结束位置, 比如end_idx = 15，表示要在第15个字符后插入引用
        # 这些索引指向原始文本中的位置
        # 但是因为我们从末尾开始迭代
        # 所以相对于已经处理过的字符串部分，这些索引仍然保持有效
        end_idx = citation_info["end_index"]

        # 遍历该引用的所有段落（segments）
        # 为每个段落创建Markdown链接：[标题](链接)
        # 例如：" [维基百科](https://short.url/1) [百度百科](https://short.url/2)"
        marker_to_insert = ""
        for segment in citation_info["segments"]:
            marker_to_insert += f" [{segment['label']}]({segment['short_url']})"

        # Insert the citation marker at the original end_idx position
        modified_text = (
            # modified_text[:end_idx]插入位置前的文本
            # modified_text[end_idx:]插入位置后的文本
            # 什么从后往前处理？
            # 如前面解释的，这样不会影响前面引用的索引位置。如果从前往后插入，每次插入都会改变后面的字符位置，导致后续引用插入位置错误。
            modified_text[:end_idx] + marker_to_insert + modified_text[end_idx:]
        )

    return modified_text

# get_citations函数的主要作用是从Gemini模型的响应中提取和格式化引用信息。它处理模型的grounding metadata，为每个引用的文本段创建包含位置索引和链接信息的引用对象
def get_citations(response, resolved_urls_map):
    """
    Extracts and formats citation information from a Gemini model's response.

    This function processes the grounding metadata provided in the response to
    construct a list of citation objects. Each citation object includes the
    start and end indices of the text segment it refers to, and a string
    containing formatted markdown links to the supporting web chunks.

    Args:
        response: The response object from the Gemini model, expected to have
                  a structure including `candidates[0].grounding_metadata`.
                  It also relies on a `resolved_map` being available in its
                  scope to map chunk URIs to resolved URLs.

    Returns:
        list: A list of dictionaries, where each dictionary represents a citation
              and has the following keys:
              - "start_index" (int): The starting character index of the cited
                                     segment in the original text. Defaults to 0
                                     if not specified.
              - "end_index" (int): The character index immediately after the
                                   end of the cited segment (exclusive).
              - "segments" (list[str]): A list of individual markdown-formatted
                                        links for each grounding chunk.
              - "segment_string" (str): A concatenated string of all markdown-
                                        formatted links for the citation.
              Returns an empty list if no valid candidates or grounding supports
              are found, or if essential data is missing.
    """
    # 最终返回的对象，是一个嵌套着词典的列表
    citations = []

    # Ensure response and necessary nested structures are present
    if not response or not response.candidates:
        return citations

    # 如果大模型返回的第一个candidate内容里不包含元数据则返回空列表
    candidate = response.candidates[0]
    if (
        not hasattr(candidate, "grounding_metadata")
        or not candidate.grounding_metadata
        or not hasattr(candidate.grounding_metadata, "grounding_supports")
    ):
        return citations

    # 函数遍历每个grounding_support，这些是Gemini模型生成的引用信息
    for support in candidate.grounding_metadata.grounding_supports:
        citation = {}

        # Ensure segment information is present
        if not hasattr(support, "segment") or support.segment is None:
            continue  # Skip this support if segment info is missing

        # 获取起始索引，如果未指定，则默认为0
        start_index = (
            support.segment.start_index
            if support.segment.start_index is not None
            else 0
        )

        # Ensure end_index is present to form a valid segment
        if support.segment.end_index is None:
            continue  # Skip if end_index is missing, as it's crucial

        # Add 1 to end_index to make it an exclusive end for slicing/range purposes
        # (assuming the API provides an inclusive end_index)
        citation["start_index"] = start_index
        citation["end_index"] = support.segment.end_index

        citation["segments"] = []
        if (
            # 这里检查support对象是否存在名为 "grounding_chunk_indices" 的属性
            hasattr(support, "grounding_chunk_indices")
            # 检查grounding_chunk_indices是否为空值，在Python中，任何非空、非零的值都被认为是True
            and support.grounding_chunk_indices
        ):
            for ind in support.grounding_chunk_indices:
                try:
                    chunk = candidate.grounding_metadata.grounding_chunks[ind]
                    resolved_url = resolved_urls_map.get(chunk.web.uri, None)
                    citation["segments"].append(
                        {
                            "label": chunk.web.title.split(".")[:-1][0],
                            "short_url": resolved_url,
                            "value": chunk.web.uri,
                        }
                    )
                except (IndexError, AttributeError, NameError):
                    # Handle cases where chunk, web, uri, or resolved_map might be problematic
                    # For simplicity, we'll just skip adding this particular segment link
                    # In a production system, you might want to log this.
                    pass
        citations.append(citation)
    return citations
