# \EchoAlphaApi

All URIs are relative to *http://localhost*

Method | HTTP request | Description
------------- | ------------- | -------------
[**echo_alpha_echo**](EchoAlphaApi.md#echo_alpha_echo) | **POST** /echo-alpha/echo | 
[**echo_alpha_info**](EchoAlphaApi.md#echo_alpha_info) | **GET** /echo-alpha/info | 



## echo_alpha_echo

> models::EchoAlphaEchoResponse echo_alpha_echo(echo_alpha_echo_request)


### Parameters


Name | Type | Description  | Required | Notes
------------- | ------------- | ------------- | ------------- | -------------
**echo_alpha_echo_request** | [**EchoAlphaEchoRequest**](EchoAlphaEchoRequest.md) |  | [required] |

### Return type

[**models::EchoAlphaEchoResponse**](echo-alpha.EchoResponse.md)

### Authorization

No authorization required

### HTTP request headers

- **Content-Type**: application/json
- **Accept**: application/json

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)


## echo_alpha_info

> models::EchoAlphaInfoResponse echo_alpha_info()


### Parameters

This endpoint does not need any parameter.

### Return type

[**models::EchoAlphaInfoResponse**](echo-alpha.InfoResponse.md)

### Authorization

No authorization required

### HTTP request headers

- **Content-Type**: Not defined
- **Accept**: application/json

[[Back to top]](#) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to Model list]](../README.md#documentation-for-models) [[Back to README]](../README.md)

