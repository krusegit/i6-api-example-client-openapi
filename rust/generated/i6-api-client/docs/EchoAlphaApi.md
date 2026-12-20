# \EchoAlphaApi

All URIs are relative to *http://localhost*

Method | HTTP request | Description
------------- | ------------- | -------------
[**echo_alpha_echo**](EchoAlphaApi.md#echo_alpha_echo) | **POST** /echo-alpha/echo | Echo a message
[**echo_alpha_info**](EchoAlphaApi.md#echo_alpha_info) | **GET** /echo-alpha/info | Identity and uptime of the serving instance



## echo_alpha_echo

> models::EchoAlphaEchoResponse echo_alpha_echo(echo_alpha_echo_request)
Echo a message

Returns `message` concatenated `repeat` times (no separator).

### Parameters


Name | Type | Description  | Required | Notes
------------- | ------------- | ------------- | ------------- | -------------
**echo_alpha_echo_request** | [**EchoAlphaEchoRequest**](EchoAlphaEchoRequest.md) |  | [required] |

### Return type

[**models::EchoAlphaEchoResponse**](EchoAlphaEchoResponse.md)

### Authorization

No authorization required

### HTTP request headers

- **Content-Type**: application/json
- **Accept**: application/json

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)


## echo_alpha_info

> models::EchoAlphaInfoResponse echo_alpha_info()
Identity and uptime of the serving instance

Reports the API name, version, instance id and uptime.

### Parameters

This endpoint does not need any parameter.

### Return type

[**models::EchoAlphaInfoResponse**](EchoAlphaInfoResponse.md)

### Authorization

No authorization required

### HTTP request headers

- **Content-Type**: Not defined
- **Accept**: application/json

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

